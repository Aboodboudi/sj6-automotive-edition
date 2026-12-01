#include "../App/PreviewTiming.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    assert(PreviewFrameStateAt(5.99, 0, -1) == PreviewAwaitingFrame);
    assert(PreviewFrameStateAt(6, 0, -1) == PreviewOpenTimedOut);
    assert(PreviewFrameStateAt(0.449, 0, 0) == PreviewFreshFrame);
    assert(PreviewFrameStateAt(0.450, 0, 0) == PreviewStaleFrame);
    assert(PreviewFrameStateAt(2.10, 2, 1.99) == PreviewAwaitingFrame);
    assert(PreviewFrameStateAt(2.10, 2, 2.09) == PreviewFreshFrame);
    assert(PreviewFrameStateAt(3, 2, 2.50) == PreviewStaleFrame);
    puts("7 preview timing checks passed");
    return 0;
}
