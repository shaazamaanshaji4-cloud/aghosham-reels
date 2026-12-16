"""Round-head stick characters (our own design) for the new reel style. Each character = fixed look + voice + role."""
import cairocffi as cairo, math
OUT = (0.07, 0.07, 0.09)
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))
CAST = [
 # id, Malayalam name, English, gender, age, job, skin, hair, outfit, colour, extras, role
 ("rajeev", "രാജീവ്", "Rajeev", "M", 42, "textile shop owner", "#c98d63", "side", "shirt_mundu", "#2f6db5", ["mustache"], "worried owner"),
 ("anitha", "അനിത", "Anitha", "F", 38, "chartered accountant", "#d9a07a", "bun", "saree", "#8e2c5f", ["glasses", "bindi"], "expert"),
 ("faisal", "ഫൈസൽ", "Faisal", "M", 29, "café owner", "#b8784f", "quiff", "tshirt", "#e0663a", ["beard"], "young founder"),
 ("meera", "മീര", "Meera", "F", 26, "home baker", "#e2b08b", "ponytail", "apron", "#f3a6b8", [], "beginner"),
 ("thomas", "തോമസ്", "Thomas", "M", 55, "retired bank manager", "#c48a64", "bald", "kurta", "#d9c89a", ["mustache", "glasses"], "wise elder"),
 ("shahana", "ഷഹാന", "Shahana", "F", 31, "boutique owner", "#d6a079", "hijab", "kurta_f", "#2a9d8f", [], "smart seller"),
 ("vishnu", "വിഷ്ണു", "Vishnu", "M", 24, "fresher / app founder", "#c69067", "messy", "hoodie", "#5b5f97", [], "curious youngster"),
 ("latha", "ലത", "Latha", "F", 50, "grocery shop owner", "#b97c56", "bun", "nighty", "#e9c46a", ["bindi"], "practical aunty"),
 ("arjun", "അർജുൻ", "Arjun", "M", 35, "government office clerk", "#c08560", "side", "shirt_tuck", "#f1f1f1", ["glasses"], "officer"),
 ("nisha", "നിഷ", "Nisha", "F", 33, "lawyer", "#d8a684", "long", "blazer", "#22223b", [], "expert"),
 ("babu", "ബാബു", "Babu", "M", 47, "returned Gulf NRI", "#a8714c", "short", "shirt", "#4caf50", ["mustache"], "worried owner"),
 ("riya", "റിയ", "Riya", "F", 23, "Instagram seller", "#e6b896", "long", "crop", "#ff7f50", [], "beginner"),
]
def build_of(c):
    if c[4] < 14: return "kid"
    if c[4] < 17: return "short"
    return BUILD.get(c[0]) or ["normal","normal","tall","short","heavy","normal","tall","heavy"][sum(map(ord,c[0]))%8]
BUILD={}
def char(cx, cy, s, c, mood="talk", pose=None, build=None, walk=None):
    id, mn, en, g, age, job, skin, hair, outfit, col, ex, role = c
    build = build or build_of(c)
    L = {"tall":175,"short":60,"kid":70}.get(build,110); WM = 1.35 if build=="heavy" else (0.9 if build=="tall" else 1.0)
    s0 = s; s = s*0.74 if build=="kid" else s
    h_ = sum(map(ord,id)); FSH = [(1,1),(1.08,.94),(.93,1.07),(1.04,1.0),(1,1.04)][h_%5]
    def ctx_draw(ctx):
        CUR.update(id=id,age=age,g=g,outfit=outfit,hair=hair,ex=ex,col=col,skin=skin,pose=pose,h=h_,walk=walk)
        H = 95 * s; bx, by = cx, cy + 232*s0 - (122+L)*s + (45*s if pose=='sit' else 0)
        ctx.set_line_width(7 * s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        # legs
        ctx.set_source_rgb(*OUT)
        if pose == 'sit': chair(ctx,bx,by,s,L)
        for dx in (() if pose=='sit' else (-22, 22)):
            sw = 0 if walk is None else math.sin(walk*2*math.pi + (0 if dx<0 else math.pi))*0.35
            fx_ = bx + dx*s + math.sin(sw)*L*s; fy_ = by + 120*s + math.cos(sw)*L*s
            ctx.move_to(bx + dx*s, by + 120*s); ctx.line_to(fx_, fy_); ctx.stroke()
            ctx.arc(fx_ + (6 if dx > 0 else -6)*s, fy_ + 2*s, 9*s, 0, 2*math.pi); ctx.fill()
        # body
        body_h = 175 if outfit in ("saree", "nighty", "shirt_mundu", "kurta", "kurta_f", "apron", "kasavu", "lungi", "nurse", "jubba") else 140
        w = 60 * s * WM; top = by - 10*s
        ctx.new_path(); r = 26*s
        ctx.arc(bx - w + r, top + r, r, math.pi, 1.5*math.pi); ctx.arc(bx + w - r, top + r, r, 1.5*math.pi, 0)
        ctx.line_to(bx + w + (12*s if body_h > 150 else 0), top + body_h*s); ctx.line_to(bx - w - (12*s if body_h > 150 else 0), top + body_h*s); ctx.close_path()
        ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if outfit == "shirt_mundu":
            ctx.rectangle(bx - w - 12*s, top + 95*s, 2*w + 24*s, 80*s); ctx.set_source_rgb(0.97, 0.96, 0.9); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if outfit == "kasavu":
            ctx.rectangle(bx - w - 12*s, top + body_h*s - 22*s, 2*w + 24*s, 16*s); ctx.set_source_rgb(*rgb("#d4a017")); ctx.fill()
            ctx.move_to(bx + w - 8*s, top + 4*s); ctx.line_to(bx - w + 10*s, top + body_h*s - 10*s); ctx.set_source_rgb(*rgb("#d4a017")); ctx.set_line_width(16*s); ctx.stroke(); ctx.set_line_width(7*s)
        if outfit == "lungi":
            ctx.save(); ctx.rectangle(bx - w - 12*s, top + 95*s, 2*w + 24*s, 80*s); ctx.clip(); ctx.set_source_rgb(*rgb("#1d4e89")); ctx.paint()
            ctx.set_source_rgba(1,1,1,.55); ctx.set_line_width(4*s)
            for k in range(-6,7): ctx.move_to(bx + k*18*s, top+95*s); ctx.line_to(bx + k*18*s, top+175*s); ctx.stroke()
            for k in range(5): ctx.move_to(bx-w-12*s, top+(105+k*16)*s); ctx.line_to(bx+w+12*s, top+(105+k*16)*s); ctx.stroke()
            ctx.restore(); ctx.set_line_width(7*s); ctx.rectangle(bx - w - 12*s, top + 95*s, 2*w + 24*s, 80*s); ctx.set_source_rgb(*OUT); ctx.stroke()
        if outfit == "nurse":
            ctx.rectangle(bx-8*s, top+40*s, 16*s, 44*s); ctx.rectangle(bx-22*s, top+54*s, 44*s, 16*s); ctx.set_source_rgb(.85,.15,.2); ctx.fill()
        if outfit == "uniform":
            ctx.rectangle(bx - w, top + 92*s, 2*w, 14*s); ctx.set_source_rgb(.25,.18,.1); ctx.fill()
            for sd in (-1,1): ctx.rectangle(bx + sd*30*s - 14*s, top + 30*s, 28*s, 24*s); ctx.set_source_rgb(*OUT); ctx.set_line_width(4*s); ctx.stroke()
            ctx.set_line_width(7*s)
        if outfit == "school":
            ctx.rectangle(bx - w, top + 90*s, 2*w, 50*s); ctx.set_source_rgb(*rgb("#1d3557")); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
            ctx.move_to(bx, top+6*s); ctx.line_to(bx-8*s, top+60*s); ctx.line_to(bx, top+70*s); ctx.line_to(bx+8*s, top+60*s); ctx.close_path(); ctx.set_source_rgb(.8,.1,.1); ctx.fill()
        if outfit == "jubba":
            ctx.move_to(bx, top+4*s); ctx.line_to(bx, top+70*s); ctx.set_source_rgb(*OUT); ctx.stroke()
            for k in range(3): ctx.arc(bx+10*s, top + (20 + k*18)*s, 3.5*s, 0, 2*math.pi); ctx.fill()
        if outfit == "saree":
            ctx.move_to(bx + w - 8*s, top + 4*s); ctx.line_to(bx - w + 10*s, top + body_h*s - 10*s); ctx.set_source_rgb(*rgb("#f4d35e")); ctx.set_line_width(14*s); ctx.stroke(); ctx.set_line_width(7*s)
        if outfit == "apron":
            ctx.rectangle(bx - 38*s, top + 30*s, 76*s, 120*s); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if outfit in ("blazer", "shirt_tuck", "shirt", "shirt_mundu"):
            ctx.move_to(bx - 16*s, top + 2*s); ctx.line_to(bx, top + 26*s); ctx.line_to(bx + 16*s, top + 2*s); ctx.set_source_rgb(*OUT); ctx.stroke()
            for k in range(3): ctx.arc(bx, top + (40 + k*24)*s, 3.5*s, 0, 2*math.pi); ctx.fill()
        body_extras(ctx,bx,top,w,s)
        arms(ctx,bx,top,w,s,mood,pose)
        if pose=='sit': sit_legs(ctx,bx,by,s,col)
        # head
        hy = top - H + 6*s
        ctx.save(); ctx.translate(bx, hy); ctx.scale(*FSH); ctx.translate(-bx, -hy)
        if hair not in ("hijab", "long", "bob"):
            for sd in (-1,1): ctx.arc(bx + sd*H*0.98, hy + 8*s, 18*s, 0, 2*math.pi); ctx.set_source_rgb(*rgb(skin)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if hair == "hijab":
            ctx.arc(bx, hy, H + 16*s, 0, 2*math.pi); ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if hair == "bob":
            ctx.rectangle(bx - H - 8*s, hy - 10*s, 2*H + 16*s, H*0.85); ctx.set_source_rgb(0.12, 0.08, 0.06); ctx.fill()
        if hair in ("long",):
            ctx.rectangle(bx - H - 6*s, hy, 2*H + 12*s, H + 30*s); ctx.set_source_rgb(0.12, 0.08, 0.06); ctx.fill()
        ctx.arc(bx, hy, H, 0, 2*math.pi); ctx.set_source_rgb(*rgb(skin)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        HC = (0.12, 0.08, 0.06) if age < 50 else ((0.55, 0.55, 0.55) if age < 70 else (0.85, 0.85, 0.85))
        if hair not in ("bald", "hijab"):
            ctx.new_path(); ctx.arc(bx, hy, H, math.pi*1.05, math.pi*1.95)
            dip = {"wavy":0.4,"bob":0.45,"receding":0.05,"curly":0.5,"plait":0.4,"cap":0.4,"spiky":0.3,"side": 0.35, "short": 0.45, "quiff": 0.2, "messy": 0.3, "bun": 0.45, "ponytail": 0.45, "long": 0.4}[hair]
            ctx.curve_to(bx + H*0.6, hy - H*dip, bx - H*0.2, hy - H*(dip+0.25), bx - H*0.98, hy - H*0.1); ctx.close_path()
            ctx.set_source_rgb(*HC); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
            if hair == "quiff": ctx.arc(bx + 20*s, hy - H*0.95, 26*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill()
            if hair == "bun": ctx.arc(bx, hy - H - 14*s, 26*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
            if hair == "ponytail": ctx.arc(bx + H + 6*s, hy - 10*s, 22*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
            if hair == "messy":
                for k in range(5): ctx.move_to(bx - 50*s + k*25*s, hy - H*0.85); ctx.line_to(bx - 40*s + k*25*s, hy - H*1.1); ctx.set_source_rgb(*HC); ctx.set_line_width(12*s); ctx.stroke()
                ctx.set_line_width(7*s)
            if hair == "wavy":
                for sd in (-1,1):
                    for k in range(3): ctx.arc(bx + sd*H*0.92, hy - 30*s + k*28*s, 17*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill()
            if hair == "curly":
                for k in range(9): a=math.pi*(1.0+k/8); ctx.arc(bx+H*math.cos(a)*0.95, hy+H*math.sin(a)*0.95, 20*s,0,2*math.pi); ctx.set_source_rgb(*HC); ctx.fill()
            if hair == "plait":
                for k in range(5): ctx.arc(bx - H*0.95, hy + 20*s + k*30*s, 16*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(4*s); ctx.stroke()
                ctx.set_line_width(7*s)
            if hair == "spiky":
                for k in range(6): x0=bx-60*s+k*24*s; ctx.move_to(x0,hy-H*0.7); ctx.line_to(x0+12*s,hy-H*1.25); ctx.line_to(x0+24*s,hy-H*0.7); ctx.close_path(); ctx.set_source_rgb(*HC); ctx.fill()
            if hair == "cap":
                ctx.new_path(); ctx.arc(bx, hy-38*s, H*0.98, math.pi, 2*math.pi); ctx.close_path(); ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
                ctx.rectangle(bx, hy-44*s, H*1.25, 14*s); ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        if hair == "bald":
            ctx.arc(bx - H*0.95, hy + 5*s, 14*s, 0, 2*math.pi); ctx.arc(bx + H*0.95, hy + 5*s, 14*s, 0, 2*math.pi); ctx.set_source_rgb(*HC); ctx.fill()
        if "beard" in ex:
            ctx.new_path(); ctx.arc(bx, hy, H, 0.02*math.pi, 0.98*math.pi); ctx.arc_negative(bx, hy + 6*s, H*0.80, 0.88*math.pi, 0.12*math.pi); ctx.close_path()
            ctx.set_source_rgb(*((0.12,0.08,0.06) if age < 50 else (0.55,0.55,0.55))); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(5*s); ctx.stroke(); ctx.set_line_width(7*s)
        # face
        ctx.set_source_rgba(*rgb("#e86f6f"), 0.45)
        for dx in (-48, 48): ctx.arc(bx + dx*s, hy + 22*s, 14*s, 0, 2*math.pi); ctx.fill()
        face(ctx,bx,hy,s,mood)
        if "mustache" in ex:
            ctx.set_source_rgb(*OUT)
            ctx.set_line_width(10*s); ctx.move_to(bx - 26*s, hy + 26*s); ctx.curve_to(bx - 10*s, hy + 16*s, bx + 10*s, hy + 16*s, bx + 26*s, hy + 26*s); ctx.stroke()
        if "glasses" in ex:
            ctx.set_source_rgb(*OUT); ctx.set_line_width(5*s)
            for dx in (-30, 30): ctx.arc(bx + dx*s, hy - 5*s, 18*s, 0, 2*math.pi); ctx.stroke()
            ctx.move_to(bx - 12*s, hy - 5*s); ctx.line_to(bx + 12*s, hy - 5*s); ctx.stroke()
        if "bindi" in ex:
            ctx.arc(bx, hy - 40*s, 6*s, 0, 2*math.pi); ctx.set_source_rgb(0.85, 0.1, 0.1); ctx.fill()
        head_extras(ctx,bx,hy,H,s)
        ctx.restore()
        hand_extras(ctx,bx,top,w,s,L,by)
    return ctx_draw

def face(ctx,bx,hy,s,mood):
    P=math.pi; ctx.set_source_rgb(*OUT); ctx.set_line_width(6*s)
    def brow(l,r):  # tilt in px for inner end (+ = down)
        for dx,t in ((-30,l),(30,r)):
            inner = bx+dx*s+(14*s if dx<0 else -14*s); outer = bx+dx*s+(-14*s if dx<0 else 14*s)
            ctx.move_to(outer,hy-30*s); ctx.line_to(inner,hy-30*s+t*s); ctx.stroke()
    def eyes(kind="dot"):
        for dx in (-30,30):
            x=bx+dx*s; y=hy-5*s
            if kind=="dot": ctx.arc(x,y,8*s,0,2*P); ctx.fill()
            elif kind=="big": ctx.arc(x,y,13*s,0,2*P); ctx.set_source_rgb(1,1,1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke(); ctx.arc(x,y,6*s,0,2*P); ctx.fill()
            elif kind=="closed_happy": ctx.arc(x,y+4*s,10*s,P*1.1,P*1.9); ctx.stroke()
            elif kind=="closed": ctx.move_to(x-10*s,y); ctx.line_to(x+10*s,y); ctx.stroke()
            elif kind=="side": ctx.arc(x+5*s,y-3*s,8*s,0,2*P); ctx.fill()
    def mouth(kind):
        y=hy+30*s
        if kind=="smile": ctx.new_path(); ctx.arc(bx,y-2*s,24*s,0.1*P,0.9*P); ctx.close_path(); ctx.fill()
        elif kind=="grin": ctx.new_path(); ctx.arc(bx,y-6*s,32*s,0.05*P,0.95*P); ctx.close_path(); ctx.fill(); ctx.set_source_rgb(.9,.4,.45); ctx.arc(bx,y+16*s,12*s,0,P); ctx.fill(); ctx.set_source_rgb(*OUT)
        elif kind=="frown": ctx.arc(bx,y+22*s,18*s,P*1.15,P*1.85); ctx.stroke()
        elif kind=="o": ctx.arc(bx,y+8*s,14*s,0,2*P); ctx.fill()
        elif kind=="flat": ctx.move_to(bx-16*s,y+8*s); ctx.line_to(bx+16*s,y+8*s); ctx.stroke()
        elif kind=="wavy": ctx.move_to(bx-20*s,y+8*s); ctx.curve_to(bx-10*s,y,bx,y+16*s,bx+10*s,y+4*s); ctx.line_to(bx+20*s,y+10*s); ctx.stroke()
        elif kind=="smirk": ctx.move_to(bx-14*s,y+10*s); ctx.curve_to(bx,y+12*s,bx+14*s,y+6*s,bx+22*s,y-4*s); ctx.stroke()
        elif kind=="teeth": ctx.rectangle(bx-24*s,y,48*s,18*s); ctx.set_source_rgb(1,1,1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke(); ctx.move_to(bx-24*s,y+9*s); ctx.line_to(bx+24*s,y+9*s); ctx.stroke()
    M={"talk":(0,0,"dot","smile"),"happy":(-4,-4,"closed_happy","smile"),"laugh":(-6,-6,"closed_happy","grin"),
       "worried":(-10,-10,"dot","frown"),"sad":(-12,-12,"dot","frown"),"cry":(-12,-12,"closed","frown"),
       "shock":(-8,-8,"big","o"),"angry":(12,12,"dot","teeth"),"thinking":(-6,4,"side","flat"),
       "confused":(-10,6,"dot","wavy"),"proud":(6,6,"closed","smirk"),"sleepy":(0,0,"closed","o"),
       "nervous":(-8,-8,"big","wavy"),"serious":(6,6,"dot","flat"),"excited":(-8,-8,"big","grin")}
    l,r,e,m=M.get(mood,M["talk"]); h=CUR.get("h",0)
    if FLAGS.get("open"): m = "grin" if m in ("smile","grin","smirk") else ("teeth" if m=="teeth" else "o")
    elif "open" in FLAGS: m = {"grin":"smile","o":"flat","teeth":"flat"}.get(m, m)   # speaking, mouth closed between syllables
    if FLAGS.get("blink") and e in ("dot","big","side"): e = "closed"
    ctx.set_line_width((5+3*(h%3))*s*(1.25 if CUR.get("g")=="M" else 0.9)); brow(l,r); ctx.set_line_width(6*s); eyes(e)
    nk=h%4
    if nk==1: ctx.arc(bx, hy+10*s, 7*s, 0.1*P, 0.9*P); ctx.stroke()
    elif nk==2: ctx.move_to(bx-2*s, hy-2*s); ctx.line_to(bx-8*s, hy+16*s); ctx.line_to(bx+4*s, hy+16*s); ctx.stroke()
    elif nk==3: ctx.arc(bx, hy+12*s, 5*s, 0, 2*P); ctx.set_source_rgba(0,0,0,.25); ctx.fill(); ctx.set_source_rgb(*OUT)
    mouth(m)
    if CUR.get("age",0)>=58:
        ctx.set_line_width(3.5*s); ctx.set_source_rgba(0,0,0,.45)
        for sd in (-1,1): ctx.arc(bx+sd*40*s, hy+30*s, 12*s, (0.6 if sd<0 else -0.1)*P, (1.1 if sd<0 else 0.4)*P); ctx.stroke()
        for k in range(2): ctx.move_to(bx-26*s, hy-52*s-k*12*s); ctx.line_to(bx+26*s, hy-52*s-k*12*s); ctx.stroke()
        ctx.set_source_rgb(*OUT); ctx.set_line_width(6*s)
    if mood=="cry":
        ctx.set_source_rgb(.3,.6,1)
        for dx in (-30,30): ctx.move_to(bx+dx*s,hy+5*s); ctx.line_to(bx+dx*s-6*s,hy+40*s); ctx.line_to(bx+dx*s+6*s,hy+40*s); ctx.close_path(); ctx.fill()
    if mood in ("nervous","worried"):
        ctx.set_source_rgb(.45,.75,1); x=bx+70*s; y=hy-50*s; ctx.move_to(x,y-18*s); ctx.curve_to(x+14*s,y,x+12*s,y+14*s,x,y+14*s); ctx.curve_to(x-12*s,y+14*s,x-14*s,y,x,y-18*s); ctx.fill()
    if mood=="angry":
        ctx.set_source_rgb(.9,.15,.1); x=bx+75*s; y=hy-75*s
        for a in range(4): ctx.save(); ctx.translate(x,y); ctx.rotate(a*P/2); ctx.rectangle(4*s,-3*s,16*s,6*s); ctx.fill(); ctx.restore()
    if mood=="sleepy":
        ctx.select_font_face("sans",0,1); ctx.set_font_size(36*s); ctx.set_source_rgb(*OUT); ctx.move_to(bx+70*s,hy-60*s); ctx.show_text("z"); ctx.set_font_size(26*s); ctx.move_to(bx+100*s,hy-90*s); ctx.show_text("z")
    if mood in ("thinking","confused"):
        ctx.select_font_face("sans",0,1); ctx.set_font_size(54*s); ctx.set_source_rgb(*OUT); ctx.move_to(bx+72*s,hy-60*s); ctx.show_text("?")
    if mood=="excited":
        ctx.set_source_rgb(1,.8,.1)
        for (dx,dy) in ((-95,-80),(95,-80)): ctx.arc(bx+dx*s,hy+dy*s,9*s,0,2*P); ctx.fill()
MOODS=["talk","happy","laugh","excited","proud","worried","nervous","sad","cry","shock","angry","thinking","confused","serious","sleepy"]

def hand(ctx,x,y,s): ctx.arc(x,y,14*s,0,2*math.pi); ctx.set_source_rgb(1,1,1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
def limb(ctx,a,b,c=None):
    ctx.set_source_rgb(*OUT); ctx.move_to(*a)
    if c: ctx.line_to(*c)
    ctx.line_to(*b); ctx.stroke()
def box(ctx,x,y,w,h,col):
    ctx.rectangle(x,y,w,h); ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
def arms(ctx,bx,top,w,s,mood,pose):
    L=(bx-w+6*s, top+30*s); R=(bx+w-6*s, top+30*s); hy=top-89*s
    up = mood in ("happy","shock","laugh","angry","proud","excited")
    P=pose or ("up" if up else "down")
    if P in ("brush","camera","mic","pot","canvas"):
        CUR["P"]=P
        if art_pose(ctx,bx,top,w,s,P): return
    if P=="sit": P="file" if mood=="serious" else "down"
    CUR["P"]=P if pose!="sit" else "sit"
    if P=="down":
        for sh,sd in ((L,-1),(R,1)): e=(bx+sd*(w+45*s),top+95*s); limb(ctx,sh,e); hand(ctx,*e,s)
    elif P=="up":
        for sh,sd in ((L,-1),(R,1)): e=(bx+sd*(w+45*s),top-40*s); limb(ctx,sh,e); hand(ctx,*e,s)
    elif P=="point":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s)
        e=(bx+w+120*s,top+10*s); limb(ctx,R,e); hand(ctx,*e,s); ctx.move_to(e[0]+10*s,e[1]); ctx.line_to(e[0]+40*s,e[1]-4*s); ctx.stroke()
    elif P=="head":
        for sh,sd in ((L,-1),(R,1)): e=(bx+sd*70*s,hy-60*s); limb(ctx,sh,e,(bx+sd*(w+60*s),top-20*s)); hand(ctx,*e,s)
    elif P=="crossed":
        limb(ctx,L,(bx+40*s,top+60*s)); limb(ctx,R,(bx-40*s,top+70*s)); hand(ctx,bx+40*s,top+60*s,s); hand(ctx,bx-40*s,top+70*s,s)
    elif P=="chin":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s); e=(bx+20*s,hy+75*s); limb(ctx,R,e,(bx+w+40*s,top+60*s)); hand(ctx,*e,s)
    elif P=="phone":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s)
        e=(bx+108*s,hy+30*s); limb(ctx,R,e,(bx+w+60*s,top+60*s)); box(ctx,e[0]-14*s,e[1]-62*s,26*s,56*s,"#222222"); hand(ctx,*e,s)
    elif P in ("file","laptop","cash","tea"):
        for sh,sd in ((L,-1),(R,1)): limb(ctx,sh,(bx+sd*50*s,top+75*s),(bx+sd*(w+30*s),top+70*s))
        if P=="file": box(ctx,bx-60*s,top+20*s,120*s,80*s,"#f4d35e"); ctx.rectangle(bx-40*s,top+40*s,80*s,6*s); ctx.fill()
        if P=="laptop": box(ctx,bx-75*s,top+10*s,150*s,90*s,"#adb5bd"); ctx.arc(bx,top+55*s,8*s,0,2*math.pi); ctx.set_source_rgb(1,1,1); ctx.fill()
        if P=="cash":
            for k in range(3): box(ctx,bx-60*s+k*14*s,top+30*s-k*14*s,100*s,50*s,"#7cb518")
        if P=="tea":
            box(ctx,bx-22*s,top+40*s,44*s,50*s,"#ffffff"); ctx.set_source_rgb(.8,.6,.3); ctx.rectangle(bx-18*s,top+46*s,36*s,10*s); ctx.fill()
        for sd in (-1,1): hand(ctx,bx+sd*50*s,top+75*s,s)
    elif P=="shrug":
        for sh,sd in ((L,-1),(R,1)): e=(bx+sd*(w+70*s),top-10*s); limb(ctx,sh,e,(bx+sd*(w+40*s),top+60*s)); hand(ctx,*e,s)
    elif P=="wave":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s); e=(bx+w+60*s,top-90*s); limb(ctx,R,e,(bx+w+60*s,top+30*s)); hand(ctx,*e,s)
def chair(ctx,bx,by,s,L):
    g=by+(122+L-45)*s; seat=by+128*s
    box(ctx,bx-95*s,seat-190*s,24*s,190*s,"#8d5524"); box(ctx,bx-95*s,seat,215*s,24*s,"#8d5524")
    for dx in (-90,100): ctx.rectangle(bx+dx*s,seat+24*s,14*s,max(g-seat-24*s,0)); ctx.set_source_rgb(.45,.28,.12); ctx.fill()
    CH["g"]=g
CH={}
def sit_legs(ctx,bx,by,s,col):
    g=CH.get("g",by+232*s)
    ctx.new_path(); ctx.rectangle(bx-55*s,by+96*s,165*s,34*s); ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
    for dx in (75,100):
        limb(ctx,(bx+dx*s,by+130*s),(bx+dx*s+10*s,g)); ctx.arc(bx+dx*s+20*s,g,10*s,0,2*math.pi); ctx.fill()
def art_pose(ctx,bx,top,w,s,P):
    L=(bx-w+6*s, top+30*s); R=(bx+w-6*s, top+30*s); PI=math.pi
    if P=="brush":
        e=(bx-w-30*s,top+60*s); limb(ctx,L,e); ctx.save(); ctx.translate(*e); ctx.scale(1.3,0.9); ctx.arc(0,0,38*s,0,2*PI); ctx.restore()
        ctx.set_source_rgb(.85,.65,.4); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        for k,c in enumerate(("#e63946","#ffd166","#06d6a0","#118ab2")): ctx.arc(e[0]-20*s+k*14*s,e[1]-8*s,6*s,0,2*PI); ctx.set_source_rgb(*rgb(c)); ctx.fill()
        hand(ctx,*e,s); e2=(bx+w+70*s,top-30*s); limb(ctx,R,e2,(bx+w+50*s,top+50*s))
        ctx.set_source_rgb(.45,.28,.12); ctx.set_line_width(6*s); ctx.move_to(e2[0],e2[1]); ctx.line_to(e2[0]+30*s,e2[1]-60*s); ctx.stroke()
        ctx.set_source_rgb(.9,.2,.3); ctx.arc(e2[0]+32*s,e2[1]-64*s,7*s,0,2*PI); ctx.fill(); ctx.set_line_width(7*s); hand(ctx,*e2,s); return True
    if P=="camera":
        cx_=bx+w+80*s; cy_=top+20*s
        limb(ctx,L,(cx_-50*s,cy_+25*s),(bx-10*s,top+90*s)); limb(ctx,R,(cx_+50*s,cy_+25*s),(bx+w+40*s,top+80*s))
        box(ctx,cx_-60*s,cy_-40*s,120*s,75*s,"#222222"); ctx.arc(cx_,cy_-2*s,24*s,0,2*PI); ctx.set_source_rgb(.5,.7,.9); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        for sd in (-1,1): hand(ctx,cx_+sd*50*s,cy_+25*s,s)
        return True
    if P=="mic":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s); e2=(bx+w+55*s,top-5*s); limb(ctx,R,e2,(bx+w+40*s,top+70*s))
        box(ctx,e2[0]-6*s,e2[1]-10*s,12*s,60*s,"#333333"); ctx.arc(e2[0],e2[1]-22*s,18*s,0,2*PI); ctx.set_source_rgb(.6,.6,.65); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke(); hand(ctx,*e2,s); return True
    if P=="pot":
        for sh,sd in ((L,-1),(R,1)): limb(ctx,sh,(bx+sd*55*s,top+70*s),(bx+sd*(w+30*s),top+70*s))
        ctx.save(); ctx.translate(bx,top+75*s); ctx.scale(1,1.1); ctx.arc(0,0,55*s,0,2*PI); ctx.restore(); ctx.set_source_rgb(.7,.4,.2); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        box(ctx,bx-30*s,top+5*s,60*s,16*s,"#8a4b23")
        for sd in (-1,1): hand(ctx,bx+sd*55*s,top+70*s,s)
        return True
    if P=="canvas":
        e=(bx-w-45*s,top+95*s); limb(ctx,L,e); hand(ctx,*e,s)
        box(ctx,bx+w+20*s,top-70*s,130*s,170*s,"#fffdf5"); ctx.set_source_rgb(.95,.6,.2); ctx.arc(bx+w+85*s,top-10*s,30*s,0,2*PI); ctx.fill()
        ctx.set_source_rgb(.2,.5,.3); ctx.rectangle(bx+w+30*s,top+40*s,110*s,40*s); ctx.fill()
        e2=(bx+w+20*s,top+40*s); limb(ctx,R,e2); hand(ctx,*e2,s); return True
    return False
POSES=["down","up","point","head","crossed","chin","phone","file","laptop","cash","tea","shrug","wave","sit"]

def fx(ctx,kind,x,y,s=1.0,t=0.0):
    """comic effects; t = 0..1 animation phase"""
    P=math.pi
    if kind=="money":
        for k in range(6):
            a=k*1.1+t*3; xx=x+math.cos(a)*140*s; yy=y-80*s-((t*300+k*60)%300)*s
            ctx.save(); ctx.translate(xx,yy); ctx.rotate(a); box(ctx,-34*s,-18*s,68*s,36*s,"#7cb518"); ctx.arc(0,0,9*s,0,2*P); ctx.set_source_rgb(.85,.95,.7); ctx.fill(); ctx.restore()
    elif kind=="fire":
        for k,(col,r) in enumerate((("#ff4800",1.0),("#ff9e00",0.7),("#ffdd00",0.4))):
            ctx.new_path(); w=90*s*r; h=(170+20*math.sin(t*12))*s*r
            ctx.move_to(x-w,y); ctx.curve_to(x-w,y-h*.6,x-w*.2,y-h*.7,x,y-h); ctx.curve_to(x+w*.2,y-h*.7,x+w,y-h*.6,x+w,y); ctx.close_path()
            ctx.set_source_rgb(*rgb(col)); ctx.fill_preserve()
            if k==0: ctx.set_source_rgb(*OUT); ctx.set_line_width(5*s); ctx.stroke()
    elif kind=="bulb":
        ctx.arc(x,y,45*s,0,2*P); ctx.set_source_rgb(1,.92,.3); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(6*s); ctx.stroke()
        box(ctx,x-20*s,y+40*s,40*s,26*s,"#adb5bd")
        for a in range(0,360,45):
            r=math.radians(a); ctx.move_to(x+math.cos(r)*62*s,y+math.sin(r)*62*s); ctx.line_to(x+math.cos(r)*(85+10*math.sin(t*10))*s,y+math.sin(r)*(85+10*math.sin(t*10))*s); ctx.set_source_rgb(1,.8,.1); ctx.stroke()
    elif kind=="impact":
        ctx.new_path()
        for i in range(16):
            r=(110 if i%2==0 else 55)*s*(1+0.1*math.sin(t*15)); a=i*P/8
            ctx.line_to(x+math.cos(a)*r,y+math.sin(a)*r)
        ctx.close_path(); ctx.set_source_rgb(1,.85,.1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(6*s); ctx.stroke()
        ctx.select_font_face("sans",0,1); ctx.set_font_size(60*s); ctx.move_to(x-40*s,y+20*s); ctx.set_source_rgb(.85,.1,.1); ctx.show_text("!!")
    elif kind=="sparkle":
        for k,(dx,dy) in enumerate(((-120,-60),(110,-90),(-80,90),(130,60))):
            sz=(26+10*math.sin(t*10+k))*s; cx_,cy_=x+dx*s,y+dy*s; ctx.new_path()
            for i in range(8): r=sz if i%2==0 else sz*.3; a=i*P/4; ctx.line_to(cx_+math.cos(a)*r,cy_+math.sin(a)*r)
            ctx.close_path(); ctx.set_source_rgb(1,.85,.2); ctx.fill()
    elif kind=="heart":
        for k in range(3):
            yy=y-((t*200+k*70)%210)*s; xx=x+(k-1)*70*s; r=22*s
            ctx.new_path(); ctx.arc(xx-r,yy,r,P,0); ctx.arc(xx+r,yy,r,P,0); ctx.line_to(xx,yy+2.2*r); ctx.close_path(); ctx.set_source_rgb(.93,.2,.35); ctx.fill()
    elif kind=="rain_cloud":
        ctx.set_source_rgb(.45,.5,.58)
        for dx,r in ((-50,45),(0,60),(55,45)): ctx.arc(x+dx*s,y,r*s,0,2*P); ctx.fill()
        ctx.set_source_rgb(.3,.6,1); ctx.set_line_width(5*s)
        for k in range(5): yy=y+50*s+((t*200+k*37)%90)*s; ctx.move_to(x-60*s+k*30*s,yy); ctx.line_to(x-66*s+k*30*s,yy+20*s); ctx.stroke()
    elif kind=="speed":
        ctx.set_source_rgba(*OUT,.6); ctx.set_line_width(5*s)
        for k in range(6): yy=y-100*s+k*40*s; ctx.move_to(x-(160+(k%2)*40)*s,yy); ctx.line_to(x-60*s,yy); ctx.stroke()
    elif kind=="graph_up":
        box(ctx,x-90*s,y-90*s,180*s,140*s,"#ffffff"); ctx.set_source_rgb(.2,.7,.3); ctx.set_line_width(8*s)
        ctx.move_to(x-70*s,y+30*s); ctx.line_to(x-25*s,y); ctx.line_to(x+10*s,y+15*s); ctx.line_to(x+70*s,y-60*s); ctx.stroke()
    elif kind=="graph_down":
        box(ctx,x-90*s,y-90*s,180*s,140*s,"#ffffff"); ctx.set_source_rgb(.85,.15,.15); ctx.set_line_width(8*s)
        ctx.move_to(x-70*s,y-60*s); ctx.line_to(x-25*s,y-20*s); ctx.line_to(x+10*s,y-35*s); ctx.line_to(x+70*s,y+30*s); ctx.stroke()
    elif kind=="question":
        ctx.select_font_face("sans",0,1)
        for k,(dx,dy,sz) in enumerate(((-60,0,90),(40,-50,70),(90,30,55))): ctx.set_font_size(sz*s); ctx.move_to(x+dx*s,y+dy*s+5*math.sin(t*10+k)*s); ctx.set_source_rgb(*OUT); ctx.show_text("?")
    elif kind=="tick":
        ctx.arc(x,y,60*s,0,2*P); ctx.set_source_rgb(.2,.75,.35); ctx.fill(); ctx.set_source_rgb(1,1,1); ctx.set_line_width(14*s); ctx.move_to(x-28*s,y); ctx.line_to(x-6*s,y+24*s); ctx.line_to(x+30*s,y-24*s); ctx.stroke()
    elif kind=="cross":
        ctx.arc(x,y,60*s,0,2*P); ctx.set_source_rgb(.88,.2,.2); ctx.fill(); ctx.set_source_rgb(1,1,1); ctx.set_line_width(14*s)
        for d in (1,-1): ctx.move_to(x-25*s,y-25*s*d); ctx.line_to(x+25*s,y+25*s*d); ctx.stroke()
FX=["money","fire","bulb","impact","sparkle","heart","rain_cloud","speed","graph_up","graph_down","question","tick","cross"]

CUR={}
FLAGS={}   # per-draw: open (mouth open while speaking), blink
GOLD=(.85,.65,.13)
def body_extras(ctx,bx,top,w,s):
    o=CUR["outfit"]; h=CUR["h"]; P=math.pi
    if o in ("shirt","shirt_tuck","uniform") and h%2==0:
        ctx.rectangle(bx+18*s, top+30*s, 30*s, 28*s); ctx.set_source_rgb(*OUT); ctx.set_line_width(3*s); ctx.stroke()
        ctx.rectangle(bx+24*s, top+16*s, 6*s, 26*s); ctx.set_source_rgb(.1,.3,.8); ctx.fill(); ctx.set_line_width(7*s)
    if CUR["g"]=="F" and o in ("saree","kasavu","kurta_f") and CUR["age"]>=30 and CUR["hair"]!="hijab":
        ctx.arc(bx, top+4*s, 26*s, 0.15*P, 0.85*P); ctx.set_source_rgb(*GOLD); ctx.set_line_width(4*s); ctx.stroke(); ctx.set_line_width(7*s)
    if o in ("lungi","shirt_mundu") and h%3!=1:
        ctx.move_to(bx-w+4*s, top+2*s); ctx.line_to(bx-w-14*s, top+80*s); ctx.line_to(bx-w+16*s, top+86*s); ctx.line_to(bx-w+30*s, top+6*s); ctx.close_path()
        ctx.set_source_rgb(.97,.95,.88); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(4*s); ctx.stroke(); ctx.set_line_width(7*s)
def head_extras(ctx,bx,hy,H,s):
    o=CUR["outfit"]; P=math.pi
    if CUR["g"]=="F" and CUR["hair"]!="hijab":
        for sd in (-1,1): ctx.arc(bx+sd*H*0.98, hy+34*s, 8*s, 0, 2*P); ctx.set_source_rgb(*GOLD); ctx.fill()
    if o=="nurse":
        ctx.rectangle(bx-40*s, hy-H-6*s, 80*s, 26*s); ctx.set_source_rgb(1,1,1); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.set_line_width(4*s); ctx.stroke()
        ctx.rectangle(bx-4*s, hy-H-2*s, 8*s, 18*s); ctx.rectangle(bx-9*s, hy-H+3*s, 18*s, 8*s); ctx.set_source_rgb(.85,.15,.2); ctx.fill(); ctx.set_line_width(7*s)
    if o=="uniform":
        ctx.new_path(); ctx.arc(bx, hy-H*0.55, H*0.9, P*1.05, P*1.95); ctx.close_path(); ctx.set_source_rgb(*rgb("#8a7a4a")); ctx.fill_preserve(); ctx.set_source_rgb(*OUT); ctx.stroke()
        ctx.rectangle(bx-H*0.95, hy-H*0.62, H*1.9, 12*s); ctx.set_source_rgb(.2,.15,.1); ctx.fill()
def hand_extras(ctx,bx,top,w,s,L,by):
    P=math.pi
    if CUR.get("P")!="down": return
    lx, ly = bx-w-45*s, top+95*s; rx, ry = bx+w+45*s, top+95*s
    if CUR["g"]=="M" and CUR["h"]%2==1:
        ctx.rectangle(lx+4*s, ly-30*s, 16*s, 14*s); ctx.set_source_rgb(.15,.15,.15); ctx.fill()
    if CUR["g"]=="F" and CUR["outfit"] in ("saree","kasavu","kurta_f"):
        for k in range(2): ctx.arc(rx-6*s, ry-26*s-k*9*s, 11*s, 0.0, 2*P); ctx.set_source_rgb(*GOLD); ctx.set_line_width(4*s); ctx.stroke()
        ctx.set_line_width(7*s)
    if CUR["age"]>=65:
        ctx.move_to(rx, ry); ctx.line_to(rx+6*s, by+(122+L)*s); ctx.set_source_rgb(.45,.28,.12); ctx.set_line_width(9*s); ctx.stroke()
        ctx.arc(rx-8*s, ry-4*s, 14*s, P, 2*P); ctx.stroke(); ctx.set_line_width(7*s)
