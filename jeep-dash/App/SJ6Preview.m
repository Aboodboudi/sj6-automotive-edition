#import "SJ6Preview.h"
#import "SJ6RTSPTargets.h"
#import <Network/Network.h>
#import <QuartzCore/QuartzCore.h>

static NSString * const CameraHost = @"192.168.1.254";
static NSString * const CameraPreview = @"rtsp://192.168.1.254/sjcam.mov";
static const NSUInteger MaxHeader = 16 * 1024;
static const NSUInteger MaxBody = 64 * 1024;
static const NSUInteger MaxAccessUnit = 2 * 1024 * 1024;

static uint16_t Read16(const uint8_t *bytes)
{
    return (uint16_t)((bytes[0] << 8) | bytes[1]);
}

static uint32_t Read32(const uint8_t *bytes)
{
    return ((uint32_t)Read16(bytes) << 16) | Read16(bytes + 2);
}

static NSString *Trim(NSString *value)
{
    return [value stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
}

static NSInteger ReadNumber(NSString *value, NSInteger maximum)
{
    if (value.length == 0 || value.length > 10 ||
        [value rangeOfCharacterFromSet:[[NSCharacterSet characterSetWithCharactersInString:@"0123456789"] invertedSet]].location != NSNotFound) {
        return -1;
    }
    long long number = value.longLongValue;
    return number <= maximum ? (NSInteger)number : -1;
}

typedef NS_ENUM(NSUInteger, RTSPRequest) {
    RTSPDescribe, RTSPSetup, RTSPPlay, RTSPKeepAlive, RTSPTeardown
};

@interface SJ6Preview ()
@property (atomic, copy, readwrite, nullable) NSString *failure;
@property (atomic, copy, readwrite) NSString *openingDetail;
@end

@implementation SJ6Preview {
    dispatch_queue_t _queue;
    nw_connection_t _connection;
    dispatch_source_t _keepAlive;
    dispatch_block_t _stopCompletion;
    NSMutableData *_incoming;
    NSString *_sessionID;
    NSString *_playURL;
    RTSPRequest _request;
    NSInteger _cseq;
    NSInteger _payloadType;
    NSInteger _rtpChannel;
    BOOL _replyPending;
    BOOL _playing;
    BOOL _stopping;

    NSMutableData *_accessUnit;
    NSMutableData *_fragment;
    NSData *_sps;
    NSData *_pps;
    BOOL _haveSequence;
    uint16_t _lastSequence;
    BOOL _haveTimestamp;
    uint32_t _timestamp;
    BOOL _haveSamplePTS;
    uint32_t _lastSampleRTP;
    int64_t _samplePTS;
    BOOL _hasSlice;
    BOOL _hasIDR;
    uint32_t _sampleNALTypes;
    BOOL _needsIDR;
    CMVideoFormatDescriptionRef _format;
}

- (instancetype)init
{
    if ((self = [super init])) {
        _queue = dispatch_queue_create("jeepdash.sj6.preview", DISPATCH_QUEUE_SERIAL);
        _incoming = [NSMutableData data];
        _accessUnit = [NSMutableData data];
        _playURL = CameraPreview;
        _openingDetail = @"Couldn’t connect to the camera. Join the SJ6 Wi-Fi, then tap Refresh.";
        _needsIDR = YES;
        _rtpChannel = -1;
    }
    return self;
}

- (void)start
{
    dispatch_async(_queue, ^{
        nw_parameters_t parameters = nw_parameters_create_secure_tcp(NW_PARAMETERS_DISABLE_PROTOCOL,
                                                                     NW_PARAMETERS_DEFAULT_CONFIGURATION);
        nw_parameters_set_required_interface_type(parameters, nw_interface_type_wifi);
        nw_endpoint_t endpoint = nw_endpoint_create_host(CameraHost.UTF8String, "554");
        self->_connection = nw_connection_create(endpoint, parameters);
        nw_connection_set_queue(self->_connection, self->_queue);
        __weak typeof(self) weakSelf = self;
        nw_connection_set_state_changed_handler(self->_connection, ^(nw_connection_state_t state, nw_error_t error) {
            [weakSelf connectionChanged:state];
        });
        nw_connection_start(self->_connection);
    });
}

- (void)connectionChanged:(nw_connection_state_t)state
{
    if (state == nw_connection_state_ready && !_stopping && _cseq == 0) {
        [self receive];
        [self send:RTSPDescribe to:CameraPreview];
    } else if (state == nw_connection_state_waiting && !_stopping) {
        nw_path_t path = nw_connection_copy_current_path(_connection);
        if (path && nw_path_get_unsatisfied_reason(path) == nw_path_unsatisfied_reason_local_network_denied) {
            self.openingDetail = @"iPadOS blocked Local Network access. Tap Allow if prompted, then tap Refresh.";
        }
    } else if (state == nw_connection_state_failed) {
        if (_stopping) nw_connection_cancel(_connection);
        else [self fail:@"Camera connection failed. Check Wi-Fi and Local Network access."];
    } else if (state == nw_connection_state_cancelled) {
        _connection = nil;
        dispatch_block_t completion = _stopCompletion;
        _stopCompletion = nil;
        if (completion) dispatch_async(dispatch_get_main_queue(), completion);
    }
}

- (void)requestKeyframe
{
    dispatch_async(_queue, ^{
        self->_needsIDR = YES;
        self->_haveSamplePTS = NO;
        self->_samplePTS = 0;
    });
}

- (void)stopWithCompletion:(dispatch_block_t)completion
{
    dispatch_async(_queue, ^{
        self->_stopping = YES;
        self.onSample = nil;
        [self resetDecoder];
        if (self->_keepAlive) {
            dispatch_source_cancel(self->_keepAlive);
            self->_keepAlive = nil;
        }
        if (!self->_connection) {
            dispatch_async(dispatch_get_main_queue(), completion);
            return;
        }
        self->_stopCompletion = completion;
        if (self->_sessionID.length && !self->_replyPending && !self.failure) {
            [self send:RTSPTeardown to:self->_playURL];
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 250 * NSEC_PER_MSEC), self->_queue, ^{
                if (self->_connection) nw_connection_cancel(self->_connection);
            });
        } else {
            nw_connection_cancel(self->_connection);
        }
    });
}

- (void)fail:(NSString *)message
{
    if (_stopping || self.failure) return;
    self.failure = message;
    self.onSample = nil;
    if (_connection) nw_connection_cancel(_connection);
}

- (NSString *)methodForRequest:(RTSPRequest)request
{
    return @[@"DESCRIBE", @"SETUP", @"PLAY", @"GET_PARAMETER", @"TEARDOWN"][request];
}

- (void)send:(RTSPRequest)request to:(NSString *)url
{
    NSString *method = [self methodForRequest:request];
    if (request == RTSPDescribe || request == RTSPSetup || request == RTSPPlay) {
        self.openingDetail = [NSString stringWithFormat:@"Connected to the SJ6. No RTSP %@ reply arrived.", method];
    }
    _request = request;
    _replyPending = YES;
    NSInteger sequence = ++_cseq;
    NSMutableString *message = [NSMutableString stringWithFormat:@"%@ %@ RTSP/1.0\r\nCSeq: %ld\r\nUser-Agent: JeepDash/0.1\r\n", method, url, (long)sequence];
    if (_sessionID) [message appendFormat:@"Session: %@\r\n", _sessionID];
    if (request == RTSPDescribe) [message appendString:@"Accept: application/sdp\r\n"];
    if (request == RTSPSetup) [message appendString:@"Transport: RTP/AVP/TCP;unicast;interleaved=0-1\r\n"];
    [message appendString:@"\r\n"];
    NSData *bytes = [message dataUsingEncoding:NSUTF8StringEncoding];
    dispatch_data_t payload = dispatch_data_create(bytes.bytes, bytes.length, _queue, DISPATCH_DATA_DESTRUCTOR_DEFAULT);
    __weak typeof(self) weakSelf = self;
    nw_connection_send(_connection, payload, NW_CONNECTION_DEFAULT_MESSAGE_CONTEXT, true, ^(nw_error_t error) {
        if (error) [weakSelf fail:@"Camera connection ended."];
    });
    if (request == RTSPKeepAlive) {
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC), _queue, ^{
            typeof(self) session = weakSelf;
            if (session && session->_replyPending && session->_cseq == sequence) {
                [session fail:@"The camera did not answer the preview keepalive."];
            }
        });
    }
}

- (void)receive
{
    __weak typeof(self) weakSelf = self;
    nw_connection_receive(_connection, 1, 16 * 1024, ^(dispatch_data_t content, nw_content_context_t context, bool complete, nw_error_t error) {
        typeof(self) session = weakSelf;
        if (!session || !session->_connection || session.failure) return;
        if (content) {
            dispatch_data_apply(content, ^bool(dispatch_data_t region, size_t offset, const void *bytes, size_t size) {
                [session->_incoming appendBytes:bytes length:size];
                return true;
            });
            [session parseIncoming];
        }
        if (!session->_connection || session.failure) return;
        if (error || complete) {
            if (session->_stopping) nw_connection_cancel(session->_connection);
            else [session fail:@"The camera closed the preview connection."];
        } else {
            [session receive];
        }
    });
}

- (void)parseIncoming
{
    NSData *separator = [@"\r\n\r\n" dataUsingEncoding:NSASCIIStringEncoding];
    while (_incoming.length && !self.failure) {
        const uint8_t *bytes = _incoming.bytes;
        if (bytes[0] == '$') {
            if (_incoming.length < 4) return;
            NSUInteger size = Read16(bytes + 2);
            if (_incoming.length < size + 4) return;
            if (!_stopping && _playing && bytes[1] == _rtpChannel) [self handleRTP:bytes + 4 length:size];
            [_incoming replaceBytesInRange:NSMakeRange(0, size + 4) withBytes:NULL length:0];
            continue;
        }
        NSUInteger blank = 0;
        while (blank < _incoming.length && (bytes[blank] == '\r' || bytes[blank] == '\n')) blank++;
        if (blank) {
            [_incoming replaceBytesInRange:NSMakeRange(0, blank) withBytes:NULL length:0];
            continue;
        }
        NSRange headerEnd = [_incoming rangeOfData:separator options:0 range:NSMakeRange(0, _incoming.length)];
        if (headerEnd.location == NSNotFound && _incoming.length <= MaxHeader) return;
        if (headerEnd.location == NSNotFound || headerEnd.location > MaxHeader) {
            [self fail:@"Camera response header is too large."];
            return;
        }
        NSString *header = [[NSString alloc] initWithBytes:bytes length:headerEnd.location encoding:NSISOLatin1StringEncoding];
        NSArray<NSString *> *lines = [header componentsSeparatedByString:@"\r\n"];
        NSArray<NSString *> *status = [lines.firstObject componentsSeparatedByString:@" "];
        NSMutableDictionary<NSString *, NSString *> *fields = [NSMutableDictionary dictionary];
        for (NSUInteger i = 1; i < lines.count; i++) {
            NSRange colon = [lines[i] rangeOfString:@":"];
            if (colon.location == NSNotFound) continue;
            NSString *key = Trim([lines[i] substringToIndex:colon.location]).lowercaseString;
            NSString *value = Trim([lines[i] substringFromIndex:NSMaxRange(colon)]);
            if (fields[key] && ![fields[key] isEqualToString:value]) {
                [self fail:@"Camera returned conflicting RTSP headers."];
                return;
            }
            fields[key] = value;
        }
        NSInteger length = fields[@"content-length"] ? ReadNumber(fields[@"content-length"], MaxBody) : 0;
        if (length < 0 || status.count < 2 || ![status[0] isEqualToString:@"RTSP/1.0"]) {
            [self fail:@"Camera returned an invalid RTSP response."];
            return;
        }
        NSUInteger bodyStart = NSMaxRange(headerEnd);
        if (_incoming.length < bodyStart + (NSUInteger)length) return;
        NSData *body = [_incoming subdataWithRange:NSMakeRange(bodyStart, (NSUInteger)length)];
        [_incoming replaceBytesInRange:NSMakeRange(0, bodyStart + (NSUInteger)length) withBytes:NULL length:0];
        if (!_replyPending || ReadNumber(fields[@"cseq"], NSIntegerMax) != _cseq) {
            [self fail:@"Camera returned an unexpected RTSP response."];
            return;
        }
        _replyPending = NO;
        if (_stopping) {
            if (_connection) nw_connection_cancel(_connection);
            return;
        }
        NSInteger code = ReadNumber(status[1], 999);
        if (code != 200) {
            NSString *method = [self methodForRequest:_request];
            NSString *message = code >= 100
                ? [NSString stringWithFormat:@"The camera rejected %@ (RTSP %ld).", method, (long)code]
                : [NSString stringWithFormat:@"The camera sent an invalid %@ reply.", method];
            [self fail:message];
            return;
        }
        [self handleReply:fields body:body];
    }
}

- (nullable NSString *)videoControlFromSDP:(NSData *)body base:(NSString *)base
{
    NSString *sdp = [[NSString alloc] initWithData:body encoding:NSUTF8StringEncoding];
    BOOL videoSection = NO;
    BOOL inMedia = NO;
    NSString *videoControl = nil;
    NSString *aggregateControl = nil;
    NSString *format = nil;
    NSInteger payload = -1;
    for (NSString *raw in [sdp componentsSeparatedByCharactersInSet:NSCharacterSet.newlineCharacterSet]) {
        NSString *line = Trim(raw);
        if ([line hasPrefix:@"m="]) {
            if (videoSection && videoControl && payload >= 0) break;
            inMedia = YES;
            videoSection = [line hasPrefix:@"m=video "];
            if (videoSection) {
                videoControl = nil;
                format = nil;
                payload = -1;
            }
        } else if ([line hasPrefix:@"a=control:"]) {
            NSString *candidate = [line substringFromIndex:10];
            if (videoSection) videoControl = candidate;
            else if (!inMedia) aggregateControl = candidate;
        } else if (videoSection && [line hasPrefix:@"a=rtpmap:"]) {
            NSArray<NSString *> *parts = [[line substringFromIndex:9] componentsSeparatedByString:@" "];
            if (parts.count == 2 && [parts[1].uppercaseString isEqualToString:@"H264/90000"]) payload = ReadNumber(parts[0], 127);
        } else if (videoSection && [line hasPrefix:@"a=fmtp:"]) {
            format = [line substringFromIndex:7];
        }
    }
    if (payload < 0 || !videoControl.length) return nil;
    NSString *match = [NSString stringWithFormat:@"%ld ", (long)payload];
    if ([format hasPrefix:match]) {
        for (NSString *entry in [[format substringFromIndex:match.length] componentsSeparatedByString:@";"]) {
            NSString *parameter = Trim(entry);
            if ([parameter isEqualToString:@"packetization-mode=2"]) return nil;
            if (![parameter hasPrefix:@"sprop-parameter-sets="]) continue;
            NSString *values = [parameter substringFromIndex:@"sprop-parameter-sets=".length];
            for (NSString *value in [values componentsSeparatedByString:@","]) {
                NSData *nal = [[NSData alloc] initWithBase64EncodedString:Trim(value) options:0];
                if (nal.length && nal.length <= MaxHeader) [self saveParameterSet:nal.bytes length:nal.length];
            }
        }
    }
    _playURL = SJ6RTSPPlaybackTarget(base, aggregateControl, CameraHost);
    if (!_playURL) return nil;
    _payloadType = payload;
    return SJ6RTSPTrackTarget(base, videoControl, CameraHost);
}

- (void)handleReply:(NSDictionary<NSString *, NSString *> *)fields body:(NSData *)body
{
    if (_request == RTSPDescribe) {
        NSString *base = fields[@"content-base"] ?: fields[@"content-location"];
        if (base) base = SJ6RTSPResolveControl(base, CameraPreview, CameraHost);
        else base = CameraPreview;
        NSString *track = base ? [self videoControlFromSDP:body base:base] : nil;
        if (track) [self send:RTSPSetup to:track];
        else [self fail:@"The camera did not offer a supported H.264 preview."];
    } else if (_request == RTSPSetup) {
        NSString *sessionID = Trim([fields[@"session"] componentsSeparatedByString:@";"].firstObject);
        NSArray<NSString *> *transport = [fields[@"transport"].lowercaseString componentsSeparatedByString:@";"];
        for (NSString *entry in transport) {
            if (![Trim(entry) hasPrefix:@"interleaved="]) continue;
            NSArray<NSString *> *channels = [[Trim(entry) substringFromIndex:12] componentsSeparatedByString:@"-"];
            if (channels.count == 2 && ReadNumber(channels[1], 255) >= 0) _rtpChannel = ReadNumber(channels[0], 255);
        }
        if (!sessionID.length || sessionID.length > 128 || _rtpChannel < 0 ||
            ![Trim(transport.firstObject) isEqualToString:@"rtp/avp/tcp"] ||
            [sessionID rangeOfCharacterFromSet:NSCharacterSet.whitespaceAndNewlineCharacterSet].location != NSNotFound) {
            [self fail:@"The camera did not accept interleaved TCP preview."];
            return;
        }
        _sessionID = sessionID;
        [self send:RTSPPlay to:_playURL];
    } else if (_request == RTSPPlay) {
        _playing = YES;
        self.openingDetail = @"The SJ6 accepted PLAY, but no valid video packets arrived.";
        _keepAlive = dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER, 0, 0, _queue);
        dispatch_source_set_timer(_keepAlive, dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC), 3 * NSEC_PER_SEC, 50 * NSEC_PER_MSEC);
        __weak typeof(self) weakSelf = self;
        dispatch_source_set_event_handler(_keepAlive, ^{
            typeof(self) session = weakSelf;
            if (session && !session->_replyPending && !session->_stopping && !session.failure) {
                [session send:RTSPKeepAlive to:session->_playURL];
            }
        });
        dispatch_resume(_keepAlive);
    }
}

- (void)resetAccessUnit
{
    _accessUnit.length = 0;
    _fragment = nil;
    _hasSlice = NO;
    _hasIDR = NO;
    _sampleNALTypes = 0;
}

- (void)dropAccessUnit
{
    [self resetAccessUnit];
    _needsIDR = YES;
}

- (void)handleRTP:(const uint8_t *)packet length:(NSUInteger)length
{
    if (length < 12 || (packet[0] >> 6) != 2 || (packet[1] & 127) != _payloadType) return;
    NSUInteger offset = 12 + 4 * (packet[0] & 15);
    if (offset > length) return;
    if (packet[0] & 16) {
        if (length - offset < 4) return;
        offset += 4 + 4 * (NSUInteger)Read16(packet + offset + 2);
        if (offset > length) return;
    }
    if (packet[0] & 32) {
        NSUInteger padding = packet[length - 1];
        if (!padding || padding > length - offset) return;
        length -= padding;
    }
    if (length <= offset) return;
    if (!_haveSequence) self.openingDetail = @"Video arrived. Jeep Dash is still waiting for a complete H.264 keyframe.";
    uint16_t sequence = Read16(packet + 2);
    uint32_t timestamp = Read32(packet + 4);
    if (_haveSequence && sequence == _lastSequence) return;
    if (_haveSequence && sequence != (uint16_t)(_lastSequence + 1)) [self dropAccessUnit];
    if (_haveTimestamp && _timestamp != timestamp && (_accessUnit.length || _fragment)) [self dropAccessUnit];
    _lastSequence = sequence;
    _timestamp = timestamp;
    _haveSequence = YES;
    _haveTimestamp = YES;
    if (![self handleNALPacket:packet + offset length:length - offset]) {
        [self dropAccessUnit];
        return;
    }
    if (packet[1] & 128) {
        if (_fragment) [self dropAccessUnit];
        else {
            [self decodeAccessUnit];
            [self resetAccessUnit];
        }
    }
}

- (BOOL)handleNALPacket:(const uint8_t *)bytes length:(NSUInteger)length
{
    uint8_t type = bytes[0] & 31;
    if (bytes[0] & 128) return NO;
    if (type != 28 && _fragment) return NO;
    if (type > 0 && type < 24) return [self appendNAL:bytes length:length];
    if (type == 24) {
        NSUInteger offset = 1;
        while (length - offset >= 2) {
            NSUInteger size = Read16(bytes + offset);
            offset += 2;
            if (!size || size > length - offset || ![self appendNAL:bytes + offset length:size]) return NO;
            offset += size;
        }
        return offset == length;
    }
    if (type != 28 || length < 3 || (bytes[1] & 32)) return NO;
    BOOL start = (bytes[1] & 128) != 0;
    BOOL end = (bytes[1] & 64) != 0;
    uint8_t header = (bytes[0] & 224) | (bytes[1] & 31);
    if (start) {
        if (_fragment || end) return NO;
        _fragment = [NSMutableData dataWithBytes:&header length:1];
    }
    if (!_fragment || ((const uint8_t *)_fragment.bytes)[0] != header || _fragment.length + length - 2 > MaxAccessUnit) return NO;
    [_fragment appendBytes:bytes + 2 length:length - 2];
    if (!end) return YES;
    NSData *nal = _fragment;
    _fragment = nil;
    return [self appendNAL:nal.bytes length:nal.length];
}

- (void)saveParameterSet:(const uint8_t *)bytes length:(NSUInteger)length
{
    uint8_t type = bytes[0] & 31;
    if (type != 7 && type != 8) return;
    NSData *value = [NSData dataWithBytes:bytes length:length];
    if ([value isEqualToData:type == 7 ? _sps : _pps]) return;
    if (type == 7) _sps = value;
    else _pps = value;
    [self resetDecoder];
    _needsIDR = YES;
}

- (BOOL)appendNAL:(const uint8_t *)bytes length:(NSUInteger)length
{
    uint8_t type = bytes[0] & 31;
    if ((bytes[0] & 128) || !type || type >= 24) return NO;
    if (type == 7 || type == 8) {
        if (length > MaxHeader) return NO;
        [self saveParameterSet:bytes length:length];
        return YES;
    }
    if (_accessUnit.length + length + 4 > MaxAccessUnit) return NO;
    uint8_t prefix[] = { (uint8_t)(length >> 24), (uint8_t)(length >> 16), (uint8_t)(length >> 8), (uint8_t)length };
    [_accessUnit appendBytes:prefix length:sizeof(prefix)];
    [_accessUnit appendBytes:bytes length:length];
    _sampleNALTypes |= 1u << type;
    if (type >= 1 && type <= 5) _hasSlice = YES;
    if (type == 5) _hasIDR = YES;
    return YES;
}

- (void)resetDecoder
{
    _haveSamplePTS = NO;
    _samplePTS = 0;
    if (_format) {
        CFRelease(_format);
        _format = NULL;
    }
}

- (BOOL)prepareFormat
{
    if (_format) return YES;
    if (!_sps.length || !_pps.length) {
        self.openingDetail = @"Video arrived. Still waiting for the camera’s H.264 format headers.";
        return NO;
    }
    const uint8_t *sets[] = { _sps.bytes, _pps.bytes };
    size_t sizes[] = { _sps.length, _pps.length };
    OSStatus status = CMVideoFormatDescriptionCreateFromH264ParameterSets(kCFAllocatorDefault, 2, sets, sizes, 4, &_format);
    if (status != noErr || !_format) {
        self.openingDetail = [NSString stringWithFormat:@"The H.264 format could not be opened (Core Media %d).", (int)status];
        [self resetDecoder];
        return NO;
    }
    CMVideoDimensions dimensions = CMVideoFormatDescriptionGetDimensions(_format);
    if (dimensions.width <= 0 || dimensions.width > 1280 || dimensions.height <= 0 || dimensions.height > 720) {
        [self fail:@"The camera preview dimensions are outside the supported range."];
        [self resetDecoder];
        return NO;
    }
    return YES;
}

- (NSString *)sampleSummary
{
    CMVideoDimensions dimensions = CMVideoFormatDescriptionGetDimensions(_format);
    const uint8_t *sps = _sps.bytes;
    NSString *profileLevel = _sps.length >= 4 ? [NSString stringWithFormat:@"%u/%u", sps[1], sps[3]] : @"unknown";
    NSMutableArray<NSString *> *types = [NSMutableArray array];
    for (unsigned type = 1; type < 24; type++) {
        if (_sampleNALTypes & (1u << type)) [types addObject:[@(type) stringValue]];
    }
    return [NSString stringWithFormat:@"%dx%d · profile/level %@ · %@ · %zu bytes · NAL %@ · PTS %lld/90000 (RTP %u) · SPS/PPS %zu/%zu bytes",
            dimensions.width, dimensions.height, profileLevel, _hasIDR ? @"IDR" : @"non-IDR",
            (size_t)_accessUnit.length, [types componentsJoinedByString:@","], (long long)_samplePTS, _timestamp, (size_t)_sps.length, (size_t)_pps.length];
}

- (void)decodeAccessUnit
{
    if (!_hasSlice || (_needsIDR && !_hasIDR) || ![self prepareFormat]) return;
    CFTimeInterval receivedAt = CACurrentMediaTime();
    CMBlockBufferRef block = NULL;
    CMSampleBufferRef sample = NULL;
    size_t size = _accessUnit.length;
    // Use a local zero-based timeline per format session; modular delta preserves wrap and order.
    if (_haveSamplePTS) {
        uint32_t delta = _timestamp - _lastSampleRTP;
        _samplePTS += delta <= INT32_MAX ? (int64_t)delta : (int64_t)delta - (INT64_C(1) << 32);
    }
    _lastSampleRTP = _timestamp;
    _haveSamplePTS = YES;
    CMSampleTimingInfo timing = { kCMTimeInvalid, CMTimeMake(_samplePTS, 90000), kCMTimeInvalid };
    OSStatus status = CMBlockBufferCreateWithMemoryBlock(kCFAllocatorDefault, NULL, size, kCFAllocatorDefault,
                                                       NULL, 0, size, kCMBlockBufferAssureMemoryNowFlag, &block);
    if (status == noErr) status = CMBlockBufferReplaceDataBytes(_accessUnit.bytes, block, 0, size);
    if (status == noErr) status = CMSampleBufferCreateReady(kCFAllocatorDefault, block, _format, 1, 1, &timing, 1, &size, &sample);
    if (status == noErr && sample) {
        CFArrayRef attachments = CMSampleBufferGetSampleAttachmentsArray(sample, true);
        if (attachments && CFArrayGetCount(attachments)) {
            CFMutableDictionaryRef sampleFlags = (CFMutableDictionaryRef)CFArrayGetValueAtIndex(attachments, 0);
            CFDictionarySetValue(sampleFlags, kCMSampleAttachmentKey_DisplayImmediately, kCFBooleanTrue);
            if (!_hasIDR) {
                CFDictionarySetValue(sampleFlags, kCMSampleAttachmentKey_NotSync, kCFBooleanTrue);
            }
        }
        _needsIDR = NO;
        SJ6PreviewSampleHandler handler = self.onSample;
        if (handler && !_stopping && !self.failure) {
            handler(sample, _hasIDR, receivedAt, [self sampleSummary]);
        }
    } else {
        self.openingDetail = [NSString stringWithFormat:@"The H.264 frame could not be prepared (Core Media %d).", (int)status];
        _needsIDR = YES;
    }
    if (sample) CFRelease(sample);
    if (block) CFRelease(block);
}

- (void)dealloc
{
    [self resetDecoder];
}
@end
