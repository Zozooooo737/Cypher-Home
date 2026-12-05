# Volumes de base pour le cadre et le fond, cotes en mm vues de l'extérieur (x vers la droite, y vers le bas,
# z = profondeur depuis la façade), placés dans le repère de la face avant (miroir).
import cadquery as cq

from params import BOX_H, BOX_W


# Point (x, y, z) vu de l'extérieur -> repère du modèle
def m(x, y, z=0.0):
    return cq.Vector(BOX_W - x, BOX_H - y, z)


# Pavé de x0 à x1, y0 à y1, z0 à z1
def block(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((BOX_W - x1, BOX_H - y1, z0))


# Cylindre de Ø d entre deux points
def rod(p0, p1, d):
    a, b = m(*p0), m(*p1)
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, (b - a).Length, a, b - a))


# Prisme : profil (u, v), v vers l'arrière (+z), tracé en p0 perpendiculairement à direction et extrudé de length
def prism(p0, direction, length, points):
    n = cq.Vector(-direction[0], -direction[1], direction[2])
    plane = cq.Plane(origin=m(*p0), xDir=cq.Vector(0, 0, 1).cross(n), normal=n)
    return cq.Workplane(plane).polyline(points).close().extrude(length)
