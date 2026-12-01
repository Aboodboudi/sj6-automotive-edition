#ifndef JeepDash_PreviewTiming_h
#define JeepDash_PreviewTiming_h

typedef enum {
    PreviewAwaitingFrame,
    PreviewFreshFrame,
    PreviewStaleFrame,
    PreviewOpenTimedOut,
} PreviewFrameState;

static inline PreviewFrameState PreviewFrameStateAt(double now, double openedAt, double lastFrameAt)
{
    if (lastFrameAt < openedAt) {
        return now - openedAt >= 6.0 ? PreviewOpenTimedOut : PreviewAwaitingFrame;
    }
    return now - lastFrameAt >= 0.450 ? PreviewStaleFrame : PreviewFreshFrame;
}

#endif
