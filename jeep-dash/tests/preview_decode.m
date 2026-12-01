#import "../App/SJ6Preview.h"
#import "../App/SJ6DecoderFixture.h"
#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
#include <stdio.h>

@interface SJ6Preview (DecodeReplay)
- (NSString *)videoControlFromSDP:(NSData *)body base:(NSString *)base;
- (void)handleRTP:(const uint8_t *)packet length:(NSUInteger)length;
@end

static void Feed(SJ6Preview *preview, const uint8_t *payload, NSUInteger length,
                 uint16_t sequence, uint32_t timestamp, BOOL marker)
{
    uint8_t header[] = {
        0x80, marker ? 0xe0 : 0x60, (uint8_t)(sequence >> 8), (uint8_t)sequence,
        (uint8_t)(timestamp >> 24), (uint8_t)(timestamp >> 16),
        (uint8_t)(timestamp >> 8), (uint8_t)timestamp, 0, 0, 0, 1
    };
    NSMutableData *packet = [NSMutableData dataWithBytes:header length:sizeof(header)];
    [packet appendBytes:payload length:length];
    [preview handleRTP:packet.bytes length:packet.length];
}

static BOOL DecodeWithVideoToolbox(CMSampleBufferRef sample, int expectedW, int expectedH)
{
    CMVideoFormatDescriptionRef format = CMSampleBufferGetFormatDescription(sample);
    if (!format) return NO;
    CMVideoDimensions dims = CMVideoFormatDescriptionGetDimensions(format);
    if (dims.width != expectedW || dims.height != expectedH) return NO;
    VTDecompressionSessionRef session = NULL;
    OSStatus status = VTDecompressionSessionCreate(kCFAllocatorDefault, format, NULL, NULL, NULL, &session);
    if (status != noErr || !session) return NO;
    __block BOOL ok = NO;
    status = VTDecompressionSessionDecodeFrameWithOutputHandler(session, sample, 0, NULL,
        ^(OSStatus result, VTDecodeInfoFlags flags, CVImageBufferRef image, CMTime pts, CMTime duration) {
            (void)pts;
            (void)duration;
            if (result == noErr && image && !(flags & kVTDecodeInfo_FrameDropped)) {
                ok = (CVPixelBufferGetWidth(image) == (size_t)expectedW &&
                      CVPixelBufferGetHeight(image) == (size_t)expectedH);
            }
        });
    VTDecompressionSessionInvalidate(session);
    CFRelease(session);
    return status == noErr && ok;
}

static BOOL AttachmentTrue(CMSampleBufferRef sample, CFStringRef key)
{
    CFArrayRef attachments = CMSampleBufferGetSampleAttachmentsArray(sample, false);
    if (!attachments || !CFArrayGetCount(attachments)) return NO;
    CFDictionaryRef dict = (CFDictionaryRef)CFArrayGetValueAtIndex(attachments, 0);
    return CFDictionaryGetValue(dict, key) == kCFBooleanTrue;
}

int main(void)
{
    @autoreleasepool {
        // Two synthetic black 640x360 frames from libx264 (Baseline 3.0).
        NSString *idrBase64 =
            @"ZYiEOiYoAAkCycnJycnJycnJycnJycnJycnJycnJycnJycnJycnJycnJycnJycnJ1111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111111111111111111111"
            "11111111111111111111111111111111111111111111111111111111111111114A==";
        NSData *idr = [[NSData alloc] initWithBase64EncodedString:idrBase64 options:0];
        NSData *predictive = [[NSData alloc] initWithBase64EncodedString:@"QZogJoAczA==" options:0];

        SJ6Preview *preview = [[SJ6Preview alloc] init];
        AVSampleBufferDisplayLayer *layer = [[AVSampleBufferDisplayLayer alloc] init];
        AVSampleBufferVideoRenderer *renderer = layer.sampleBufferRenderer;
        __block NSUInteger emitted = 0;
        __block BOOL lastIDR = NO;
        __block CMTime lastPTS = kCMTimeInvalid;
        __block BOOL decodedIDR = NO;
        __block BOOL displayImmediateOK = YES;
        __block BOOL notSyncOK = YES;
        __block NSString *lastSummary = nil;

        preview.onSample = ^(CMSampleBufferRef sample, BOOL isIDR, CFTimeInterval receivedAt, NSString *summary) {
            (void)receivedAt;
            emitted++;
            lastIDR = isIDR;
            lastPTS = CMSampleBufferGetPresentationTimeStamp(sample);
            lastSummary = summary;
            if (!AttachmentTrue(sample, kCMSampleAttachmentKey_DisplayImmediately)) displayImmediateOK = NO;
            if (isIDR && AttachmentTrue(sample, kCMSampleAttachmentKey_NotSync)) notSyncOK = NO;
            if (!isIDR && !AttachmentTrue(sample, kCMSampleAttachmentKey_NotSync)) notSyncOK = NO;
            if (isIDR && DecodeWithVideoToolbox(sample, 640, 360)) decodedIDR = YES;
            [renderer enqueueSampleBuffer:sample];
        };

        NSString *sdp = @"v=0\r\na=control:*\r\nm=video 0 RTP/AVP 96\r\n"
            "a=rtpmap:96 H264/90000\r\na=control:track1\r\n"
            "a=fmtp:96 packetization-mode=1;sprop-parameter-sets=Z0LAHtoCgL/lwEQAAAMABAAAAwDyPFi6gA==,aM4PyA==\r\n";
        NSString *target = [preview videoControlFromSDP:[sdp dataUsingEncoding:NSUTF8StringEncoding]
                                                 base:@"rtsp://192.168.1.254/stream0/svc0//"];
        if (!target || idr.length != 709 || predictive.length != 7) return 1;

        const uint8_t *nal = idr.bytes;
        NSUInteger offset = 1;
        for (uint16_t fragment = 0; fragment < 4; fragment++) {
            NSUInteger size = fragment == 3 ? idr.length - offset : 168;
            uint8_t fu[] = { (uint8_t)((nal[0] & 0xe0) | 28), (uint8_t)(5 | (fragment == 0 ? 0x80 : 0) | (fragment == 3 ? 0x40 : 0)) };
            NSMutableData *payload = [NSMutableData dataWithBytes:fu length:sizeof(fu)];
            [payload appendBytes:nal + offset length:size];
            Feed(preview, payload.bytes, payload.length, (uint16_t)(65534 + fragment), 90000, fragment == 3);
            offset += size;
        }
        if (emitted != 1 || !lastIDR || !decodedIDR || lastPTS.value != 0 || lastPTS.timescale != 90000) {
            fprintf(stderr, "Fragmented keyframe sample check failed: emitted=%lu summary=%s\n",
                    (unsigned long)emitted, lastSummary.UTF8String ?: "");
            return 1;
        }
        Feed(preview, predictive.bytes, predictive.length, 2, 93000, YES);
        if (emitted != 2 || lastIDR || lastPTS.value != 3000 || !displayImmediateOK || !notSyncOK || preview.failure) {
            fprintf(stderr, "Predictive frame sample check failed.\n");
            return 1;
        }
        if (renderer.status == AVQueuedSampleBufferRenderingStatusFailed) {
            fprintf(stderr, "AVSampleBufferVideoRenderer failed: %s\n", renderer.error.description.UTF8String);
            return 1;
        }
        puts("SJ6-style fragmented H.264 keyframe and predictive frame enqueued cleanly at 640x360");

        // Verify High 5.1 control sample, RTP 32-bit wrap, negative PTS delta, and keyframe gating after packet loss.
        SJ6Preview *high = [[SJ6Preview alloc] init];
        NSString *highSDP = [NSString stringWithFormat:@"m=video 0 RTP/AVP 96\r\na=rtpmap:96 H264/90000\r\na=control:track1\r\na=fmtp:96 sprop-parameter-sets=%@,%@\r\n", SJ6ControlSPS, SJ6ControlPPS];
        NSData *highIDR = [[NSData alloc] initWithBase64EncodedString:SJ6ControlIDR options:0];
        NSData *highP = [[NSData alloc] initWithBase64EncodedString:@"QZomIT/98QAAAwAAAwBBwA==" options:0];
        __block NSUInteger highCount = 0;
        __block CMTime highPTS = kCMTimeInvalid;
        __block BOOL highDecoded = NO;
        high.onSample = ^(CMSampleBufferRef sample, BOOL isIDR, CFTimeInterval receivedAt, NSString *summary) {
            (void)receivedAt;
            (void)summary;
            highCount++;
            highPTS = CMSampleBufferGetPresentationTimeStamp(sample);
            if (isIDR && DecodeWithVideoToolbox(sample, 640, 360)) highDecoded = YES;
            [renderer enqueueSampleBuffer:sample];
        };
        [high videoControlFromSDP:[highSDP dataUsingEncoding:NSUTF8StringEncoding] base:@"rtsp://192.168.1.254/"];
        uint32_t baseRTP = UINT32_MAX - 2000u;
        Feed(high, highP.bytes, highP.length, 1, baseRTP, YES);
        if (highCount != 0) return 1;
        Feed(high, highIDR.bytes, highIDR.length, 2, baseRTP, YES);
        if (highCount != 1 || !highDecoded || highPTS.value != 0 || highPTS.timescale != 90000) return 1;
        Feed(high, highP.bytes, highP.length, 3, baseRTP + 3000u, YES);
        if (highCount != 2 || highPTS.value != 3000) return 1;
        Feed(high, highIDR.bytes, highIDR.length, 4, baseRTP + 2000u, YES);
        if (highCount != 3 || highPTS.value != 2000) return 1;
        // Sequence gap must drop until the next IDR.
        Feed(high, highP.bytes, highP.length, 6, baseRTP + 5000u, YES);
        if (highCount != 3) return 1;
        Feed(high, highIDR.bytes, highIDR.length, 7, baseRTP + 8000u, YES);
        if (highCount != 4 || high.failure) return 1;
        if (renderer.status == AVQueuedSampleBufferRenderingStatusFailed) {
            fprintf(stderr, "AVSampleBufferVideoRenderer failed on High 5.1: %s\n", renderer.error.description.UTF8String);
            return 1;
        }
        [renderer flushWithRemovalOfDisplayedImage:YES completionHandler:nil];
        puts("High 5.1 sample emission, RTP wrap, negative delta, packet-loss IDR gate, and AVSampleBufferVideoRenderer enqueue passed");
    }
    return 0;
}
