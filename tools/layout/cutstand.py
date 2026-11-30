"""cutstand.py in.step out.step : cut the RA legs (keep y>=0.6), stand the connector up:
pogo axis (+Y) -> +Z, pin row at origin (model z=2.15 -> y=0), body back (y=2.0) on z=0."""
import sys, math
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Pnt, gp_Trsf, gp_Vec, gp_Ax1, gp_Dir
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.Interface import Interface_Static
r = STEPControl_Reader(); r.ReadFile(sys.argv[1]); r.TransferRoots(); s = r.OneShape()
cut = BRepAlgoAPI_Common(s, BRepPrimAPI_MakeBox(gp_Pnt(-20, 0.6, -5), gp_Pnt(20, 10, 10)).Shape()).Shape()
t1 = gp_Trsf(); t1.SetTranslation(gp_Vec(0, -2.0, -2.15))
t2 = gp_Trsf(); t2.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), math.pi / 2)  # (x,y,z)->(x,-z,y)
t = t2.Multiplied(t1)
out = BRepBuilderAPI_Transform(cut, t, True).Shape()
b = Bnd_Box(); BRepBndLib.Add_s(out, b)
print('bbox', [round(v, 2) for v in (b.CornerMin().X(), b.CornerMin().Y(), b.CornerMin().Z(), b.CornerMax().X(), b.CornerMax().Y(), b.CornerMax().Z())])
Interface_Static.SetCVal_s("write.step.unit", "MM")
w = STEPControl_Writer(); w.Transfer(out, STEPControl_AsIs); print('write', w.Write(sys.argv[2]))
