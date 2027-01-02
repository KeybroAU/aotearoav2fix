"""The paints, timbers, cloths and metals the props share."""
from kit import mat


def timber(c="8d8272", c2="6a6156", **k):          # grey weathered pine or macrocarpa
    return mat(f"timber{c}{k}", c, c2, **{"grain": 0.85, "scale": 3, "rough": 0.85, "dirt": 0.6, "bump": 0.45, "splash": 0.5, "moss": 0.35, **k})


def treated(c="8b866a", c2="6b6650", **k):         # greenish tanalised posts
    return mat(f"treated{c}{k}", c, c2, **{"grain": 0.7, "scale": 3, "rough": 0.85, "dirt": 0.5, "bump": 0.4, "splash": 0.5, "moss": 0.3, **k})


def varnish(c="7a4a26", c2="5a3219", **k):         # indoor wood with old varnish
    return mat(f"varnish{c}{k}", c, c2, **{"grain": 0.75, "scale": 3, "rough": 0.38, "wear": 0.28, "wearc": "a98a62", "dirt": 0.45, "bump": 0.1, "dust": 0.3, **k})


def painted(c, **k):                                # painted wood
    return mat(f"painted{c}{k}", c, **{"rough": 0.5, "wear": 0.4, "wearc": "94836a", "dirt": 0.5, "bump": 0.15, "dust": 0.25, **k})


def steel(**k):                                     # galvanised
    return mat(f"steel{k}", "9a9ea0", "7f8486", **{"metal": 0.8, "rough": 0.5, "rust": 0.35, "dirt": 0.4, "vary": 0.3, "scale": 14, "bump": 0.08, **k})


def chrome(**k):
    return mat(f"chrome{k}", "c9cccd", **{"metal": 1.0, "rough": 0.18, "rust": 0.28, "dirt": 0.35, "bump": 0.05, **k})


def enamel(c="e6e3d8", **k):                        # whiteware and painted steel, yellowed
    c2 = "%02x%02x%02x" % tuple(int(int(c[i:i + 2], 16) * f) for i, f in ((0, .93), (2, .89), (4, .78)))
    return mat(f"enamel{c}{k}", c, c2, **{"rough": 0.25, "rust": 0.24, "wear": 0.12, "wearc": "4a3a30", "dirt": 0.75, "bump": 0.05, **k})


def iron(c="2b2a28", **k):
    return mat(f"iron{c}{k}", c, "3a3632", **{"metal": 0.6, "rough": 0.6, "rust": 0.35, "dirt": 0.4, "bump": 0.3, "scale": 20, **k})


def plastic(c, **k):
    return mat(f"plastic{c}{k}", c, **{"rough": 0.42, "dirt": 0.5, "wear": 0.1, "wearc": "b8b4a8", "bump": 0.06, **k})


def rubber(c="1f1f1e", **k):
    return mat(f"rubber{c}{k}", c, "2c2b29", **{"rough": 0.8, "dirt": 0.5, "dirtc": "5b4f3e", "bump": 0.2, "dust": 0.3, **k})


def cloth(c, c2=None, **k):
    return mat(f"cloth{c}{c2}{k}", c, c2, **{"rough": 0.95, "dirt": 0.45, "weave": 60, "bump": 0.35, "dust": 0.2, **k})


def concrete(**k):
    return mat(f"concrete{k}", "96938a", "7c7a72", **{"rough": 0.92, "dirt": 0.6, "splash": 0.5, "moss": 0.45, "bump": 0.6, "scale": 5, "wear": 0.15, "wearc": "6d6a62", **k})


def picture(img, back="d8d4c6", **k):
    return mat(f"pic{img}{k}", back, **{"img": img, "rough": 0.5, "dirt": 0.45, "bump": 0.05, **k})


def glass(c="20282a", **k):
    return mat(f"glass{c}{k}", c, **{"rough": 0.08, "dirt": 0.5, "dirtc": "6b6656", "bump": 0.0, "metal": 0.25, **k})
