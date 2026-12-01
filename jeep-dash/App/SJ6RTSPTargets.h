#pragma once

#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

// Validate controls on the camera's existing RTSP connection.
static inline NSString * _Nullable SJ6RTSPResolveControl(NSString *control, NSString *base, NSString *host)
{
    if (!control.length || [control rangeOfCharacterFromSet:NSCharacterSet.whitespaceAndNewlineCharacterSet].location != NSNotFound) return nil;
    NSURL *url = [[NSURL URLWithString:control relativeToURL:[NSURL URLWithString:base]] absoluteURL];
    if (!url) return nil;
    NSURLComponents *parts = [NSURLComponents componentsWithURL:url resolvingAgainstBaseURL:NO];
    if (![parts.scheme.lowercaseString isEqualToString:@"rtsp"] || ![parts.host isEqualToString:host] ||
        (parts.port && parts.port.integerValue != 554) || parts.user || parts.password || parts.fragment || !parts.path.length) return nil;
    return parts.string;
}

static inline NSString * _Nullable SJ6RTSPPlaybackTarget(NSString *base, NSString * _Nullable aggregateControl, NSString *host)
{
    // The SJ6 requires the advertised double slash in the aggregate URI.
    if (!aggregateControl.length || [aggregateControl isEqualToString:@"*"]) return base;
    return SJ6RTSPResolveControl(aggregateControl, base, host);
}

static inline NSString * _Nullable SJ6RTSPTrackTarget(NSString *base, NSString *control, NSString *host)
{
    NSURLComponents *trackBase = [NSURLComponents componentsWithString:base];
    NSString *path = trackBase.percentEncodedPath;
    // Relative media controls use a single separator after the SJ6's stream path.
    while ([path hasSuffix:@"//"]) path = [path substringToIndex:path.length - 1];
    trackBase.percentEncodedPath = [path hasSuffix:@"/"] ? path : [path stringByAppendingString:@"/"];
    return SJ6RTSPResolveControl(control, trackBase.string ?: base, host);
}

NS_ASSUME_NONNULL_END
