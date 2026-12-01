#import <CoreMedia/CoreMedia.h>
#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

typedef void (^SJ6PreviewSampleHandler)(CMSampleBufferRef sample, BOOL isIDR, CFTimeInterval receivedAt, NSString *summary);

// One preview-only connection. The controller retains it until stop completes.
@interface SJ6Preview : NSObject
@property (atomic, copy, nullable) SJ6PreviewSampleHandler onSample;
@property (atomic, copy, readonly, nullable) NSString *failure;
@property (atomic, copy, readonly) NSString *openingDetail;
- (void)start;
- (void)requestKeyframe;
- (void)stopWithCompletion:(dispatch_block_t)completion;
@end

NS_ASSUME_NONNULL_END
