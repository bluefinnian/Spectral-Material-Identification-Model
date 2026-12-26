"""Grey or ductile cast iron, from an optical micrograph of a polished, unetched section.

The two hold nearly the same iron, carbon and silicon. What separates them is the shape of the graphite, flakes or balls, and a spectrum doesn't see a shape.
identify(image, composition): "ductile", "not ductile" (grey or compacted; the image can't separate those two yet) or "cannot say".
There is no trained model: dark particles are cut out, and N is the share of the graphite area in particles whose roundness, 4 area / (pi longest diameter^2), is at least 0.6.
The limits on N were written down before any image was measured. They, the trial and what it leaves open are in reports/graphite.md.
It can't tell whether the sample is cast iron: without a composition, 120 of 200 unrelated images of fracture surfaces came out as "not ductile". So it asks for a composition that is mostly iron.
scikit-image is loaded only when an image is measured.

  python -m ident.identify --graphite-image polished.png --composition Fe=93.6,C=3.5,Si=2.5
"""
import numpy as np

ROUND, DUCTILE, NOT_DUCTILE = .6, 50, 20       # roundness of a ball; N in per cent. ISO 16112 lets compacted iron hold up to 20 % balls
CARBON = (2., 5.)                              # wt %: outside this it isn't a graphitic cast iron. Our allowance, not a published limit
FEWEST = 10                                    # particles; fewer say too little. Ours too
DARK = (.02, .25)                              # share of the image that is graphite. Set after the trial, where it was 4 to 18 %
TESTED = "on 51 images of grey and ductile iron from 18 laboratories, all right, but clean ones picked by hand"
NOTE = "holds only for a cast iron, polished and not etched; crop off scale bars and labels first"


def particles(image):
    """(area, roundness) of every dark particle, and the share of the image they cover. Particles cut by the edge or under 0.02 % of the image are left out."""
    from scipy import ndimage as ndi
    from skimage import color, filters, measure, segmentation, transform
    g = np.asarray(image)
    g = color.rgb2gray(g[..., :3]) if g.ndim == 3 else g / (np.iinfo(g.dtype).max if g.dtype.kind in "ui" else 1.)
    k = 600 / min(g.shape); g = transform.rescale(g, k, order=3) if k > 1 else g
    b = ndi.median_filter(transform.rescale(g, .1, anti_aliasing=True), size=25)       # uneven lighting
    x = np.clip(filters.gaussian(g / np.maximum(transform.resize(b, g.shape, order=1), .05), 1), 0, 1.3)
    if np.ptp(x) < .05:
        return np.empty(0), np.empty(0), 0.
    dark = segmentation.clear_border(ndi.binary_fill_holes(x < filters.threshold_otsu(x)))
    p = [q for q in measure.regionprops(measure.label(dark)) if q.area >= 2e-4 * dark.size]
    return np.array([q.area for q in p], float), np.array([min(1, 4 * q.area / (np.pi * q.feret_diameter_max ** 2)) for q in p]), float(dark.mean())


def cast_iron(composition):
    """False when a composition rules a graphitic cast iron out, None when it can't tell because carbon isn't given."""
    if max(composition, key=composition.get) != "Fe":
        return False
    c = composition.get("C")
    return None if c is None else CARBON[0] <= c <= CARBON[1]


def identify(image, composition):
    """dict(answer, reason, round_share, particles, dark_share, note). `image` is a file or an array."""
    out = dict(answer="cannot say", reason="", round_share=None, particles=0, dark_share=None, note=NOTE)
    if not composition:
        return out | dict(reason="give the composition, at least that the sample is mostly iron: the image alone can't show that this is cast iron")
    iron = cast_iron(composition)
    if iron is False:
        return out | dict(reason="the composition is not that of a cast iron")
    if isinstance(image, (str, bytes)) or hasattr(image, "__fspath__"):
        from PIL import Image
        with Image.open(image) as f:
            image = np.asarray(f.convert("RGB"))
    a, r, dark = particles(image)
    out |= dict(particles=len(a), dark_share=round(dark, 3))
    if len(a) < FEWEST:
        return out | dict(reason=f"only {len(a)} whole graphite particles in the image, {FEWEST} are needed")
    n = 100 * a[r >= ROUND].sum() / a.sum(); out["round_share"] = round(float(n), 1)
    if not DARK[0] <= dark <= DARK[1]:
        return out | dict(reason=f"{dark:.0%} of the image is dark, which is not what graphite covers in a polished cast iron. Etched, worn or another material?")
    if iron is None:
        out["reason"] = "no carbon content was given, so nothing here says that this is cast iron"
    if n >= DUCTILE or n <= NOT_DUCTILE:
        return out | dict(answer="ductile" if n >= DUCTILE else "not ductile")
    return out | dict(reason="between the two limits: compacted iron, or badly formed balls")


def show(r):
    says = {"ductile": "ductile iron", "not ductile": "not ductile, so grey or compacted iron", "cannot say": "cannot say"}[r["answer"]]
    L = ["graphite shape: " + says + (f" ({r['reason']})" if r["reason"] else "")]
    if r["round_share"] is not None:
        L.append(f"  {r['round_share']:.0f} % of the graphite is in round particles, {r['particles']} particles counted")
    return "\n".join(L + ["  " + r["note"], "  tested " + TESTED])
