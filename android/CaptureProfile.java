package studio.lasereyes.link;

/** Shared by Camera1 and Camera2. Never resample frames to force a ratio. */
final class CaptureProfile {
    static int[] fit(int boxW, int boxH, int w, int h, int angle) {
        if (angle % 180 != 0) {
            int swap = w;
            w = h;
            h = swap;
        }
        double scale = Math.min((double) boxW / w, (double) boxH / h);
        return new int[]{(int) Math.round(w * scale), (int) Math.round(h * scale)};
    }

    static int score(int w, int h, int mode, int aspect, long durationNs) {
        if (w > 1280 || h > 720 || w < 320 || h < 240 || w < h)
            return Integer.MAX_VALUE;
        int goal = new int[]{360, 480, 720}[mode];
        double ratio = aspect == 2 ? 4.0 / 3 : 16.0 / 9;
        int score = 4 * Math.abs(h - goal) + Math.abs(w - (int) (goal * ratio));
        // Prefer a native match (including aligned sizes such as 848x480).
        // If unavailable, fall back to the nearest size at the target cadence.
        if (aspect != 0 && Math.abs((double) w / h - ratio) > 0.025) score += 4000;
        return score + (durationNs > 35000000 ? 10000 : 0);
    }
}
