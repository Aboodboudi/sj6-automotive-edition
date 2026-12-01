#import <AVFoundation/AVFoundation.h>
#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>
#import "PreviewTiming.h"
#import "SJ6Preview.h"

@interface JeepDashSampleDisplayView : UIView
@property (nonatomic, readonly) AVSampleBufferDisplayLayer *displayLayer;
@end

@implementation JeepDashSampleDisplayView
+ (Class)layerClass
{
    return [AVSampleBufferDisplayLayer class];
}

- (AVSampleBufferDisplayLayer *)displayLayer
{
    return (AVSampleBufferDisplayLayer *)self.layer;
}
@end

@interface JeepDashViewController : UIViewController
@end

@implementation JeepDashViewController {
    JeepDashSampleDisplayView *_video;
    UIView *_placeholder;
    UILabel *_status;
    UILabel *_detail;
    UIButton *_rearView;
    UIButton *_refresh;
    SJ6Preview *_preview;
    CFTimeInterval _lastSampleAt;
    NSString *_lastSampleSummary;
    CADisplayLink *_displayLink;
    CFTimeInterval _openedAt;
    BOOL _closing;
    BOOL _replaceWhenClosed;
    BOOL _requested;
    BOOL _showingVideo;
}

- (void)viewDidLoad
{
    [super viewDidLoad];
    self.view.backgroundColor = [UIColor colorWithRed:0.07 green:0.09 blue:0.10 alpha:1];
    self.overrideUserInterfaceStyle = UIUserInterfaceStyleDark;

    UILabel *title = [[UILabel alloc] init];
    title.text = @"Jeep Dash";
    title.font = [UIFont preferredFontForTextStyle:UIFontTextStyleHeadline];
    title.adjustsFontForContentSizeCategory = YES;
    title.accessibilityTraits = UIAccessibilityTraitHeader;

    _rearView = [self button:@"Rear View" icon:@"video" action:@selector(toggleRearView) primary:YES];
    _refresh = [self button:@"Refresh" icon:@"arrow.clockwise" action:@selector(refreshPreview) primary:NO];
    UIButton *returnButton = [self button:@"Return to CarPlay" icon:@"arrow.uturn.left" action:@selector(returnToCarPlay) primary:NO];
    UIStackView *bar = [[UIStackView alloc] initWithArrangedSubviews:@[title, [[UIView alloc] init], _rearView, _refresh, returnButton]];
    bar.alignment = UIStackViewAlignmentCenter;
    bar.spacing = 12;

    UIView *canvas = [[UIView alloc] init];
    canvas.backgroundColor = UIColor.blackColor;
    canvas.clipsToBounds = YES;
    canvas.layer.cornerRadius = 16;

    _video = [[JeepDashSampleDisplayView alloc] init];
    _video.displayLayer.videoGravity = AVLayerVideoGravityResizeAspect;
    _video.displayLayer.backgroundColor = UIColor.blackColor.CGColor;
    _video.transform = CGAffineTransformMakeScale(-1, 1);
    _video.backgroundColor = UIColor.blackColor;
    _video.accessibilityLabel = @"Rear camera preview, mirrored";
    _video.isAccessibilityElement = YES;
    [self pin:_video to:canvas];
    _lastSampleAt = -1;

    _placeholder = [[UIView alloc] init];
    _placeholder.backgroundColor = canvas.backgroundColor;
    [self pin:_placeholder to:canvas];

    _status = [[UILabel alloc] init];
    _status.textColor = UIColor.whiteColor;
    _status.font = [UIFont preferredFontForTextStyle:UIFontTextStyleTitle2];
    _status.adjustsFontForContentSizeCategory = YES;
    _status.textAlignment = NSTextAlignmentCenter;
    _status.numberOfLines = 0;
    _detail = [[UILabel alloc] init];
    _detail.font = [UIFont preferredFontForTextStyle:UIFontTextStyleBody];
    _detail.adjustsFontForContentSizeCategory = YES;
    _detail.textColor = UIColor.secondaryLabelColor;
    _detail.textAlignment = NSTextAlignmentCenter;
    _detail.numberOfLines = 0;
    UIStackView *message = [[UIStackView alloc] initWithArrangedSubviews:@[_status, _detail]];
    message.axis = UILayoutConstraintAxisVertical;
    message.alignment = UIStackViewAlignmentFill;
    message.spacing = 8;
    [_placeholder addSubview:message];
    message.translatesAutoresizingMaskIntoConstraints = NO;
    [NSLayoutConstraint activateConstraints:@[
        [message.centerYAnchor constraintEqualToAnchor:_placeholder.centerYAnchor],
        [message.leadingAnchor constraintEqualToAnchor:_placeholder.leadingAnchor constant:24],
        [message.trailingAnchor constraintEqualToAnchor:_placeholder.trailingAnchor constant:-24],
    ]];

    UILabel *caption = [[UILabel alloc] init];
    caption.text = @"Supplemental view. Check your surroundings directly.";
    caption.font = [UIFont preferredFontForTextStyle:UIFontTextStyleFootnote];
    caption.adjustsFontForContentSizeCategory = YES;
    caption.textColor = UIColor.secondaryLabelColor;
    caption.numberOfLines = 0;
    UIStackView *layout = [[UIStackView alloc] initWithArrangedSubviews:@[bar, canvas, caption]];
    layout.axis = UILayoutConstraintAxisVertical;
    layout.spacing = 14;
    layout.translatesAutoresizingMaskIntoConstraints = NO;
    [self.view addSubview:layout];
    UILayoutGuide *safe = self.view.safeAreaLayoutGuide;
    [NSLayoutConstraint activateConstraints:@[
        [layout.topAnchor constraintEqualToAnchor:safe.topAnchor constant:14],
        [layout.leadingAnchor constraintEqualToAnchor:safe.leadingAnchor constant:18],
        [layout.trailingAnchor constraintEqualToAnchor:safe.trailingAnchor constant:-18],
        [layout.bottomAnchor constraintEqualToAnchor:safe.bottomAnchor constant:-12],
    ]];

    [self idle];
    AVSampleBufferVideoRenderer *renderer = _video.displayLayer.sampleBufferRenderer;
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(rendererFailedToDecode:)
                                               name:AVSampleBufferVideoRendererDidFailToDecodeNotification
                                             object:renderer];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(rendererNeedsFlush:)
                                               name:AVSampleBufferVideoRendererRequiresFlushToResumeDecodingDidChangeNotification
                                             object:renderer];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(enteredBackground:)
                                               name:UIApplicationDidEnterBackgroundNotification object:nil];
}

- (UIButton *)button:(NSString *)title icon:(NSString *)icon action:(SEL)action primary:(BOOL)primary
{
    UIButtonConfiguration *style = primary ? [UIButtonConfiguration filledButtonConfiguration] : [UIButtonConfiguration tintedButtonConfiguration];
    style.title = title;
    style.image = [UIImage systemImageNamed:icon];
    style.imagePadding = 8;
    style.baseBackgroundColor = primary ? [UIColor colorWithRed:0.31 green:0.76 blue:0.70 alpha:1] : UIColor.secondarySystemFillColor;
    style.baseForegroundColor = primary ? UIColor.blackColor : UIColor.whiteColor;
    style.buttonSize = UIButtonConfigurationSizeLarge;
    UIButton *button = [UIButton buttonWithConfiguration:style primaryAction:nil];
    [button addTarget:self action:action forControlEvents:UIControlEventTouchUpInside];
    [button.heightAnchor constraintGreaterThanOrEqualToConstant:48].active = YES;
    [button setContentCompressionResistancePriority:UILayoutPriorityRequired forAxis:UILayoutConstraintAxisHorizontal];
    return button;
}

- (void)pin:(UIView *)view to:(UIView *)container
{
    view.translatesAutoresizingMaskIntoConstraints = NO;
    [container addSubview:view];
    [NSLayoutConstraint activateConstraints:@[
        [view.topAnchor constraintEqualToAnchor:container.topAnchor],
        [view.leadingAnchor constraintEqualToAnchor:container.leadingAnchor],
        [view.trailingAnchor constraintEqualToAnchor:container.trailingAnchor],
        [view.bottomAnchor constraintEqualToAnchor:container.bottomAnchor],
    ]];
}

- (void)showBlank:(NSString *)status detail:(NSString *)detail
{
    _showingVideo = NO;
    _lastSampleAt = -1;
    _lastSampleSummary = nil;
    _video.hidden = YES;
    [_video.displayLayer.sampleBufferRenderer flushWithRemovalOfDisplayedImage:YES completionHandler:nil];
    _placeholder.hidden = NO;
    _status.text = status;
    _detail.text = detail;
    UIAccessibilityPostNotification(UIAccessibilityLayoutChangedNotification, _status);
}

- (NSString *)describeRendererError:(NSError *)error summary:(NSString *)summary
{
    NSMutableString *text = [NSMutableString stringWithString:@"AVSampleBufferVideoRenderer decode failed"];
    if (error) {
        [text appendFormat:@": %@ (%ld)", error.domain ?: @"unknown", (long)error.code];
        if (error.localizedDescription.length) {
            [text appendFormat:@" · %@", error.localizedDescription];
        }
        NSError *underlying = error.userInfo[NSUnderlyingErrorKey];
        if ([underlying isKindOfClass:NSError.class]) {
            [text appendFormat:@"\nUnderlying: %@ (%ld)", underlying.domain ?: @"unknown", (long)underlying.code];
        }
    }
    if (summary.length) [text appendFormat:@"\n%@", summary];
    return text;
}

- (void)handleRendererFailure:(NSError *)error summary:(NSString *)summary
{
    if (!_requested || _closing || !_preview) return;
    NSString *detail = [self describeRendererError:error summary:summary ?: _lastSampleSummary];
    [self showBlank:@"Preview unavailable" detail:detail];
    [self stopPreview];
}

- (void)rendererFailedToDecode:(NSNotification *)notification
{
    NSError *error = notification.userInfo[AVSampleBufferVideoRendererDidFailToDecodeNotificationErrorKey];
    dispatch_async(dispatch_get_main_queue(), ^{
        NSError *actual = error ?: self->_video.displayLayer.sampleBufferRenderer.error;
        [self handleRendererFailure:actual summary:self->_lastSampleSummary];
    });
}

- (void)rendererNeedsFlush:(NSNotification *)notification
{
    dispatch_async(dispatch_get_main_queue(), ^{
        AVSampleBufferVideoRenderer *renderer = self->_video.displayLayer.sampleBufferRenderer;
        if (renderer.requiresFlushToResumeDecoding && self->_requested && !self->_closing && self->_preview) {
            [renderer flush];
            [self->_preview requestKeyframe];
        }
    });
}

- (void)updateButtons
{
    UIButtonConfiguration *style = _rearView.configuration;
    style.title = _requested ? @"Close View" : @"Rear View";
    style.image = [UIImage systemImageNamed:_requested ? @"video.slash" : @"video"];
    _rearView.configuration = style;
    _rearView.enabled = _requested || !_closing;
    _refresh.enabled = _requested && !_closing;
}

- (void)idle
{
    [self showBlank:@"Rear View is off" detail:@"Join the SJ6 Wi-Fi in Settings, then tap Rear View."];
    [self updateButtons];
}

- (void)toggleRearView
{
    if (_requested) {
        [self closeRearView];
        return;
    }
    if (_preview || _closing) return;
    _requested = YES;
    [self startPreviewReconnecting:NO];
}

- (void)startPreviewReconnecting:(BOOL)reconnecting
{
    [self showBlank:reconnecting ? @"Reconnecting…" : @"Connecting…" detail:@"Waiting for a fresh camera frame."];
    SJ6Preview *session = [[SJ6Preview alloc] init];
    _preview = session;
    __weak typeof(self) weakSelf = self;
    session.onSample = ^(CMSampleBufferRef sample, BOOL isIDR, CFTimeInterval receivedAt, NSString *summary) {
        CFRetain(sample);
        dispatch_async(dispatch_get_main_queue(), ^{
            typeof(self) controller = weakSelf;
            if (controller && controller->_preview == session && controller->_requested && !controller->_closing) {
                [controller enqueueSample:sample isIDR:isIDR receivedAt:receivedAt summary:summary];
            }
            CFRelease(sample);
        });
    };
    _openedAt = CACurrentMediaTime();
    _displayLink = [CADisplayLink displayLinkWithTarget:self selector:@selector(checkFrame:)];
    _displayLink.preferredFramesPerSecond = 30;
    [_displayLink addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    [session start];
    [self updateButtons];
}

- (void)enqueueSample:(CMSampleBufferRef)sample isIDR:(BOOL)isIDR receivedAt:(CFTimeInterval)receivedAt summary:(NSString *)summary
{
    AVSampleBufferVideoRenderer *renderer = _video.displayLayer.sampleBufferRenderer;
    if (renderer.status == AVQueuedSampleBufferRenderingStatusFailed) {
        [self handleRendererFailure:renderer.error summary:summary];
        return;
    }
    if (renderer.requiresFlushToResumeDecoding) {
        [renderer flush];
        if (!isIDR) {
            [_preview requestKeyframe];
            return;
        }
    }
    if (!_showingVideo && !isIDR) return;
    _lastSampleSummary = summary;
    if (!renderer.readyForMoreMediaData) {
        if (!isIDR) return;
        [renderer flush];
    }
    [renderer enqueueSampleBuffer:sample];
    if (renderer.status == AVQueuedSampleBufferRenderingStatusFailed) {
        [self handleRendererFailure:renderer.error summary:summary];
        return;
    }
    _lastSampleAt = receivedAt;
    if (!_showingVideo) {
        _showingVideo = YES;
        _video.hidden = NO;
        _placeholder.hidden = YES;
        UIAccessibilityPostNotification(UIAccessibilityLayoutChangedNotification, _video);
    }
}

- (void)checkFrame:(CADisplayLink *)displayLink
{
    AVSampleBufferVideoRenderer *renderer = _video.displayLayer.sampleBufferRenderer;
    if (renderer.status == AVQueuedSampleBufferRenderingStatusFailed) {
        [self handleRendererFailure:renderer.error summary:_lastSampleSummary];
        return;
    }
    NSString *error = _preview.failure;
    CFTimeInterval now = CACurrentMediaTime();
    PreviewFrameState state = PreviewFrameStateAt(now, _openedAt, _lastSampleAt);
    if (error || state == PreviewStaleFrame || state == PreviewOpenTimedOut) {
        NSString *detail = error ?: (state == PreviewStaleFrame ? @"No fresh frame. Tap Refresh to reconnect." : _preview.openingDetail);
        [self showBlank:@"Preview unavailable" detail:detail];
        [self stopPreview];
    }
}

- (void)refreshPreview
{
    if (!_requested || _closing) return;
    if (!_preview) {
        [self startPreviewReconnecting:YES];
        return;
    }
    _replaceWhenClosed = YES;
    [self showBlank:@"Reconnecting…" detail:@"Waiting for a fresh camera frame."];
    [self stopPreview];
}

- (void)stopPreview
{
    [_displayLink invalidate];
    _displayLink = nil;
    if (_closing || !_preview) return;
    _closing = YES;
    [self updateButtons];
    __weak typeof(self) weakSelf = self;
    [_preview stopWithCompletion:^{
        typeof(self) controller = weakSelf;
        if (!controller) return;
        controller->_preview = nil;
        controller->_closing = NO;
        if (controller->_replaceWhenClosed && controller->_requested) {
            controller->_replaceWhenClosed = NO;
            [controller startPreviewReconnecting:YES];
        } else {
            [controller updateButtons];
        }
    }];
}

- (void)closeRearView
{
    _requested = NO;
    _replaceWhenClosed = NO;
    [self stopPreview];
    [self idle];
}

- (void)enteredBackground:(NSNotification *)notification
{
    [self closeRearView];
}

- (void)returnToCarPlay
{
    [self closeRearView];
    UIAlertController *instructions = [UIAlertController alertControllerWithTitle:@"Return to CarPlay"
        message:@"Use the iPad app switcher to return to Showcase. If needed, rejoin the CarPlay network in Wi-Fi Settings."
        preferredStyle:UIAlertControllerStyleAlert];
    [instructions addAction:[UIAlertAction actionWithTitle:@"Done" style:UIAlertActionStyleDefault handler:nil]];
    [self presentViewController:instructions animated:YES completion:nil];
}
@end

@interface JeepDashSceneDelegate : UIResponder <UIWindowSceneDelegate>
@property (nonatomic, strong) UIWindow *window;
@end

@implementation JeepDashSceneDelegate
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options
{
    if (![scene isKindOfClass:UIWindowScene.class]) return;
    self.window = [[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController = [[JeepDashViewController alloc] init];
    [self.window makeKeyAndVisible];
}
@end

@interface JeepDashAppDelegate : UIResponder <UIApplicationDelegate>
@end

@implementation JeepDashAppDelegate
@end

int main(int argc, char *argv[])
{
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass(JeepDashAppDelegate.class));
    }
}
