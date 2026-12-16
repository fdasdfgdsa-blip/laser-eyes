package studio.lasereyes.link;

import java.util.Arrays;

public final class CaptureProfileTest {
    static void fit(int w, int h, int angle, int expectedW, int expectedH) {
        int[] actual = CaptureProfile.fit(1000, 600, w, h, angle);
        if (!Arrays.equals(actual, new int[]{expectedW, expectedH}))
            throw new AssertionError(Arrays.toString(actual));
    }

    static void prefer(int aspect, int w, int h, int otherW, int otherH) {
        if (CaptureProfile.score(w, h, 1, aspect, 0)
                >= CaptureProfile.score(otherW, otherH, 1, aspect, 0))
            throw new AssertionError("Unexpected profile for aspect " + aspect);
    }

    public static void main(String[] args) {
        fit(720, 480, 0, 900, 600);
        fit(720, 480, 90, 400, 600);
        fit(1280, 720, 180, 1000, 563);
        fit(640, 480, 270, 450, 600);
        fit(640, 480, 0, 800, 600);
        prefer(0, 720, 480, 640, 480);
        prefer(1, 1280, 720, 720, 480);
        prefer(2, 640, 480, 854, 480);
        if (CaptureProfile.score(854, 480, 1, 1, 50000000)
                <= CaptureProfile.score(720, 480, 1, 1, 33333333))
            throw new AssertionError("Slow profile");
    }
}
