"""Single-page screening comparison for a selected reach."""
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor


def render(reach_id, basin, r, samples):
    buf = BytesIO()
    c = Canvas(buf,pagesize=(595,842))
    c.setTitle(f"HydroSite AI | Reach {reach_id}")
    ink,muted,sea,orange = "#102D40","#425D70","#00766C","#BA4C16"

    def text(x,y,value,size=10,color=ink,bold=False,right=False):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
        (c.drawRightString if right else c.drawString)(x,y,str(value))

    def rule(y,x=42):
        c.setStrokeColor(HexColor("#CEDBE1"))
        c.setLineWidth(.6)
        c.line(x,y,553,y)

    text(42,791,"HYDROSITE AI    /    NEPAL",11,sea,True)
    text(553,791,"EXPERIMENTAL SCREENING",10,orange,True,True)
    rule(776)
    text(42,735,f"Reach {reach_id}",27,ink,True)
    text(42,712,f"{basin}    /    {r.split.upper()} SPLIT    /    NATIONAL RANK BY SUITABILITY SCORE",10,muted)
    for x,label in zip([42,322,440,553],["Metric","Original 30 m","EDSR ~15 m","Change"]):
        text(x,670,label,10,sea,True,x!=42)
    for i,(label,a,b,digits) in enumerate([
        ("Head proxy (m)",r.proxy_head_m,r.edsr_head_m,2),
        ("Theoretical power (kW)",r.proxy_power_kw,r.edsr_power_kw,2),
        ("Suitability score",r.proxy_score,r.edsr_score,6),
        ("Nepal rank",r.nepal_rank,r.edsr_rank,0),
        ("Endpoint drop (m)",r.original_drop_m,r.edsr_drop_m,2)]):
        y=640-i*30
        rule(y+18)
        text(42,y,label,11)
        for x,v in [(322,a),(440,b),(553,b-a)]:
            text(x,y,format(v,("+" if x==553 else "")+f",.{digits}f"),10,ink,x==440,True)
    rule(505)
    text(42,472,"Elevation profile",15,ink,True)
    text(345,472,"Original",10,sea,True)
    text(434,472,"EDSR (dashed)",10,orange,True)
    low=min(map(min,samples.values()))
    high=max(low+1,max(map(max,samples.values())))
    for i in range(5):
        y=299+i*35
        rule(y,103)
        text(96,y-3,f"{low+(high-low)*i/4:,.1f}",9,muted,right=True)
    for name,color in [("original",sea),("edsr",orange)]:
        c.setLineWidth(1.8)
        c.setStrokeColor(HexColor(color))
        if name=="edsr":
            c.setDash(5,3)
        p=c.beginPath()
        for i,v in enumerate(samples[name]):
            (p.lineTo if i else p.moveTo)(103+450*i/20,299+140*(v-low)/(high-low))
        c.drawPath(p)
    c.setDash()
    for i in range(5):
        text(103+112.5*i,282,f"{25*i}%",9,muted,right=i==4)
    text(42,256,"Elevation in metres at 21 evenly spaced positions along the mapped reach.",10,muted)
    text(42,219,"How to read this assessment",13,ink,True)
    for i,line in enumerate([
        "Change is EDSR minus original. A lower rank number indicates a higher screening score.",
        "Head estimates terrain range. Power uses modeled mean flow and assumes no losses.",
        "EDSR estimates a finer grid from Copernicus GLO-30. No independent 15 m survey was used.",
        "Suitability is a proxy score. Survey the intake, tailrace and discharge before design decisions.",
        "Tile boundary nearby. Reflected samples may affect the profile." if r.tile_edge else "",
        "This reach was used during model fitting." if r.split=="train" else ""]):
        text(42,197-16*i,line,10,orange if i>=4 else muted)
    rule(84)
    text(42,63,"Phase 3A / 4    |    Random Forest head estimate    |    Gradient boosting score    |    EDSR x2",9,sea,True)
    c.save()
    return buf.getvalue()
