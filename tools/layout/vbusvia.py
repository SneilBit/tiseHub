import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.FromMM; T=pcbnew.ToMM
for t in b.GetTracks():
    if t.GetNetname()!='VBUS': continue
    if t.GetClass()=='PCB_VIA':
        x,y=T(t.GetPosition().x),T(t.GetPosition().y)
        if abs(y-126.5)<0.01 and min(abs(x-112.65),abs(x-117.55))<0.01:
            t.SetPosition(pcbnew.VECTOR2I(mm(x),mm(126.55))); t.SetWidth(mm(0.7)); t.SetDrill(mm(0.35)); print('via',x)
    else:
        for get,setp in ((t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)):
            p=get(); x,y=T(p.x),T(p.y)
            if abs(y-126.5)<0.01 and min(abs(x-112.65),abs(x-117.55))<0.01:
                setp(pcbnew.VECTOR2I(mm(x),mm(126.55))); print('trk',x)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1],b)
