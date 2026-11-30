import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1])
for r in ('J2','J3','J4','J5'):
    f=b.FindFootprintByReference(r)
    if not f.HasField('MPN'):
        fld=pcbnew.PCB_FIELD(f, f.GetNextFieldOrdinal(), 'MPN')
        fld.SetText('RM-1092-A04-11'); fld.SetVisible(False); fld.SetLayer(pcbnew.F_Fab)
        fld.SetPosition(f.GetPosition())
        f.Add(fld)
    print(r, f.GetFieldsText())
pcbnew.SaveBoard(sys.argv[1],b)
b=pcbnew.LoadBoard(sys.argv[1])
for r in ('J2','J3','J4','J5'):
    f=b.FindFootprintByReference(r)
    f.GetField('Datasheet').SetText('https://www.xtpogopin.com/magnetic-connector/4-pin-magnetic-connector/magnetic-pin-connector.html')
    f.GetField('Description').SetText('4-pin magnetic pogo connector, male, right-angle THT, 2.2mm pitch')
pcbnew.SaveBoard(sys.argv[1],b)
