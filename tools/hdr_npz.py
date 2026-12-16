"""Turn a Radiance .hdr (RGBE, new-style RLE) into engine-ready float16 maps without Blender:
sharp (2048x1024), blurred (256x128), irradiance (64x32). Same output as hdri_prep.py.
python3 tools/hdr_npz.py <in.hdr> <out.npz>   (prints the brightest direction, e.g. the moon)"""
import sys, numpy as np

def read_hdr(path):
    f = open(path, 'rb'); data = f.read(); f.close()
    i = data.index(b'\n\n') + 2
    j = data.index(b'\n', i); res = data[i:j].split(); H, W = int(res[1]), int(res[3]); p = j + 1
    buf = np.frombuffer(data, np.uint8); out = np.empty((H, W, 4), np.uint8)
    for y in range(H):
        if buf[p] == 2 and buf[p + 1] == 2:
            p += 4
            for c in range(4):
                x = 0; row = out[y, :, c]
                while x < W:
                    n = int(buf[p]); p += 1
                    if n > 128:
                        n -= 128; row[x:x + n] = buf[p]; p += 1
                    else:
                        row[x:x + n] = buf[p:p + n]; p += n
                    x += n
        else:   # flat, uncompressed scanline
            out[y] = buf[p:p + W * 4].reshape(W, 4); p += W * 4
    e = out[..., 3].astype(np.int32)
    s = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0).astype(np.float32)
    return out[..., :3].astype(np.float32) * s[..., None]   # top row first

def down(a, f):
    H, W = a.shape[0] // f, a.shape[1] // f
    return a[:H * f, :W * f].reshape(H, f, W, f, 3).mean((1, 3))

def blur(a, r, n=3):
    for _ in range(n):
        k = 2 * r + 1
        p = np.concatenate([a[:, -r:], a, a[:, :r]], 1); c = np.cumsum(p, 1); c = np.concatenate([np.zeros_like(c[:, :1]), c], 1)
        a = (c[:, k:] - c[:, :-k]) / k
        p = np.concatenate([a[:1].repeat(r, 0), a, a[-1:].repeat(r, 0)], 0); c = np.cumsum(p, 0); c = np.concatenate([np.zeros_like(c[:1]), c], 0)
        a = (c[k:] - c[:-k]) / k
    return a

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    px = read_hdr(src); h, w = px.shape[:2]
    sharp = down(px, w // 2048); b = blur(down(px, w // 256), 3); irr = blur(down(px, w // 64), 5, 4)
    np.savez_compressed(dst, sharp=np.minimum(sharp, 60000).astype('f2'), blur=b.astype('f2'), irr=irr.astype('f2'))
    L = px.sum(2); y, x = np.unravel_index(np.argmax(L), L.shape)
    print('saved', dst, sharp.shape, 'mean', float(sharp.mean()), 'peak at u=%.4f v=%.4f value %.1f' % (x / w, y / h, L[y, x]))
