#import "../App/SJ6RTSPTargets.h"
#include <stdio.h>

int main(void)
{
    @autoreleasepool {
        NSString *host = @"192.168.1.254";
        NSString *resource = @"rtsp://192.168.1.254/sjcam.mov";
        NSString *advertisedBase = @"rtsp://192.168.1.254/stream0/svc0//";
        NSString *track = @"rtsp://192.168.1.254/stream0/svc0/track1";
        NSString *base = SJ6RTSPResolveControl(advertisedBase, resource, host);
        if (![base isEqualToString:advertisedBase] ||
            ![SJ6RTSPPlaybackTarget(base, @"*", host) isEqualToString:advertisedBase] ||
            ![SJ6RTSPPlaybackTarget(resource, nil, host) isEqualToString:resource] ||
            ![SJ6RTSPPlaybackTarget(base, @"/aggregate", host) isEqualToString:@"rtsp://192.168.1.254/aggregate"] ||
            ![SJ6RTSPTrackTarget(base, @"track1", host) isEqualToString:track] ||
            ![SJ6RTSPTrackTarget(base, track, host) isEqualToString:track] ||
            SJ6RTSPPlaybackTarget(base, @"rtsp://192.168.1.10/other", host) ||
            SJ6RTSPTrackTarget(base, @"rtsp://192.168.1.254:555/track1", host)) {
            fputs("SJ6 RTSP target regression failed\n", stderr);
            return 1;
        }
        puts("8 SJ6 RTSP target checks passed");
    }
    return 0;
}
