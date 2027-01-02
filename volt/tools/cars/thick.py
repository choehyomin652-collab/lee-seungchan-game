# 바퀴 자리 위 몸통 두께: 구멍이 위로 뚫린 곳 찾기
import numpy as np; from shape import FLEET
for k, C in FLEET.items():
    c = C()
    if k == 'bolt': continue
    for a, r, w, t, n in ((c.FA, c.FR, c.WF, c.TF, '앞'), (c.RA, c.RR, c.WR, c.TR, '뒤')):
        x, y = np.meshgrid(np.arange(t - w - c.inner + .004, t - .06, .01), np.arange(a - r, a + r, .01), indexing='ij'); x, y = x.ravel().astype(np.float32), y.ravel().astype(np.float32); z = np.linspace(.2, 1.1, 300, dtype=np.float32); W = np.stack([c.wells(x, y, np.full_like(x, q)) < 0 for q in z]); top = np.where(W.any(0), z[W.shape[0] - 1 - np.argmax(W[::-1], 0)], np.nan); th = -c.solid(x, y, np.nan_to_num(top, nan=.5).astype(np.float32)); th[np.isnan(top)] = 9; i = int(np.argmin(th)); print(k, n, '가장 얇은 곳', round(float(th[i]), 3), 'x', round(float(x[i]), 2), 'y', round(float(y[i]), 2), 'z', round(float(top[i]), 2), ' 뚫린 비율', round(float((th < .004).mean()), 3))
