import gmsh
import subprocess
import re
import os

msh_file = "/tmp/cyl.msh"
lc_far, lc_cyl = 0.5, 0.01

xmin, xmax = -5.0, 20.0
ymin, ymax = -5.0, 5.0
r = 0.5

gmsh.initialize()
gmsh.model.add("cylinder")


p1 = gmsh.model.geo.addPoint(xmin, ymin, 0, lc_far)
p2 = gmsh.model.geo.addPoint(xmax, ymin, 0, lc_far)
p3 = gmsh.model.geo.addPoint(xmax, ymax, 0, lc_far)
p4 = gmsh.model.geo.addPoint(xmin, ymax, 0, lc_far)

l1 = gmsh.model.geo.addLine(p1, p2)
l2 = gmsh.model.geo.addLine(p2, p3)
l3 = gmsh.model.geo.addLine(p3, p4)
l4 = gmsh.model.geo.addLine(p4, p1)

pc = gmsh.model.geo.addPoint(0, 0, 0, lc_cyl)
pc1 = gmsh.model.geo.addPoint(r, 0, 0, lc_cyl)
pc2 = gmsh.model.geo.addPoint(0, r, 0, lc_cyl)
pc3 = gmsh.model.geo.addPoint(-r, 0, 0, lc_cyl)
pc4 = gmsh.model.geo.addPoint(0, -r, 0, lc_cyl)

a1 = gmsh.model.geo.addCircleArc(pc1, pc, pc2)
a2 = gmsh.model.geo.addCircleArc(pc2, pc, pc3)
a3 = gmsh.model.geo.addCircleArc(pc3, pc, pc4)
a4 = gmsh.model.geo.addCircleArc(pc4, pc, pc1)

rect_loop = gmsh.model.geo.addCurveLoop([l1, l2, l3, l4])
cyl_loop = gmsh.model.geo.addCurveLoop([a1, a2, a3, a4])
surf = gmsh.model.geo.addPlaneSurface([rect_loop, cyl_loop])

gmsh.model.geo.synchronize()

# extrusion
thickness = 0.1
out = gmsh.model.geo.extrude(
    [(2, surf)], 0, 0, thickness, numElements=[1], recombine=True
)
gmsh.model.geo.synchronize()

# out[0] = top surface, out[1] = volume, out[2:] = lateral surfaces
front_surf = surf              # bottom (z=0)
back_surf = out[0][1]          # top (z=thickness)
volume = out[1][1]
# Боковые поверхности идут в порядке исходных кривых: l1,l2,l3,l4,a1,a2,a3,a4
l1, l2, l3, l4, a1, a2, a3, a4 = [e[1] for e in out[2:]]

# --- Физические группы ---
gmsh.model.addPhysicalGroup(2, [l4], name="inlet")
gmsh.model.addPhysicalGroup(2, [l2], name="outlet")
gmsh.model.addPhysicalGroup(2, [l1], name="bottom")
gmsh.model.addPhysicalGroup(2, [l3], name="top")
gmsh.model.addPhysicalGroup(2, [a1, a2, a3, a4], name="cylinder")

# Торцы — empty
gmsh.model.addPhysicalGroup(2, [front_surf], name="empty1")
gmsh.model.addPhysicalGroup(2, [back_surf], name="empty2")

gmsh.model.addPhysicalGroup(3, [volume], name="domain")

gmsh.model.mesh.generate(3)
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
gmsh.write(msh_file)
gmsh.finalize()

# ============================================================
# gmshToFoam
# ============================================================
print("[gen_mesh] Running gmshToFoam ...")
subprocess.run(["gmshToFoam", msh_file], check=True)

# ============================================================
# Patch constant/polyMesh/boundary
# ============================================================
boundary_path = "constant/polyMesh/boundary"
if not os.path.isfile(boundary_path):
    raise FileNotFoundError(f"{boundary_path} not found after gmshToFoam")

with open(boundary_path, "r") as f:
    text = f.read()

def set_patch_type(text, patch_name, new_type):
    pattern = re.compile(
        r'(' + re.escape(patch_name) + r'\s*\{[^}]*?type\s+)\w+(\s*;)',
        re.DOTALL
    )
    new_text, n = pattern.subn(r'\g<1>' + new_type + r'\g<2>', text)
    if n == 0:
        print(f"[gen_mesh] WARNING: patch '{patch_name}' not found in boundary")
    else:
        print(f"[gen_mesh] Set patch '{patch_name}' type -> {new_type}")
    return new_text

text = set_patch_type(text, "empty1", "empty")
text = set_patch_type(text, "empty2", "empty")

with open(boundary_path, "w") as f:
    f.write(text)
