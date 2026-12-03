"""Make the sky transparent in a skyline panorama: sky = low-texture, sky-coloured region connected to the top edge.
usage: skymask.py in.jpg out.png horizon_frac"""
import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
src, out, hz = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = Image.open(src).convert('RGB')
W = 5000; s = W / im.size[0]
sm = im.resize((W, int(im.size[1]*s)), Image.LANCZOS)
a = np.asarray(sm).astype(float) / 255
g = np.asarray(sm.convert('L').filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
gy, gx = np.gradient(g); grad = np.hypot(gx, gy)
r, gg, b = a[..., 0], a[..., 1], a[..., 2]
bright = a.mean(-1)
skyish = (bright > 0.45) & (b > 0.5) & (grad < 0.012)         # pale pink/blue/lavender, smooth
H = a.shape[0]; yh = int(hz * H)
skyish[yh:] = False                                            # never below the shoreline
lab, n = ndi.label(skyish)
top = np.unique(lab[0][lab[0] > 0])
sky = np.isin(lab, top)
# fill pinholes in sky (clouds texture), then remove thin specks of land
sky = ndi.binary_closing(sky, iterations=2)
sky = ndi.binary_fill_holes(sky | (np.arange(H)[:, None] < 2)) & (np.arange(H)[:, None] < yh)
land = ~sky
land = ndi.binary_opening(land, iterations=1)
alpha = Image.fromarray((land*255).astype(np.uint8)).resize(im.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.5))
rgba = im.copy(); rgba.putalpha(alpha)
rgba.save(out)
print(out, im.size, "sky frac", sky.mean().round(3))
