import gmsh
import subprocess
import re
import os

lc = 0.05
msh_file = "/tmp/square.msh"

gmsh.initialize()
gmsh.model.add("square")


p1 = gmsh.model.geo.addPoint(0, 0, 0, lc)
p2 = gmsh.model.geo.addPoint(1, 0, 0, lc)
p3 = gmsh.model.geo.addPoint(1, 1, 0, lc)
p4 = gmsh.model.geo.addPoint(0, 1, 0, lc)

l1 = gmsh.model.geo.addLine(p1, p2)   # bottom
l2 = gmsh.model.geo.addLine(p2, p3)   # right
l3 = gmsh.model.geo.addLine(p3, p4)   # top
l4 = gmsh.model.geo.addLine(p4, p1)   # left

loop = gmsh.model.geo.addCurveLoop([l1, l2, l3, l4])
surf = gmsh.model.geo.addPlaneSurface([loop])

gmsh.model.geo.synchronize()

# Экструзия: out[0]=top, out[1]=volume, out[2]=bottom_surface, out[3]=right_surface, ...
out = gmsh.model.geo.extrude(
    [(2, surf)], 0, 0, 0.1, numElements=[1], recombine=True
)

gmsh.model.geo.synchronize()

# Нижняя поверхность = исходная surf (z=0)
bottom_surf = surf
# Верхняя поверхность
top_surf = out[0][1]
# Боковые поверхности (в порядке линий: bottom, right, top, left)
side_surfs = [e[1] for e in out[2:]]  # [bottom_wall, right_wall, top_wall, left_wall]
# Объём
volume = out[1][1]

# Назначаем 6 отдельных Physical Groups
gmsh.model.addPhysicalGroup(2, [bottom_surf], name="empty1")
gmsh.model.addPhysicalGroup(2, [top_surf], name="empty2")
gmsh.model.addPhysicalGroup(2, [side_surfs[0]], name="bottom")
gmsh.model.addPhysicalGroup(2, [side_surfs[1]], name="right")
gmsh.model.addPhysicalGroup(2, [side_surfs[2]], name="top")
gmsh.model.addPhysicalGroup(2, [side_surfs[3]], name="left")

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
