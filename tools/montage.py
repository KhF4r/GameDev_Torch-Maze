from PIL import Image, ImageDraw
def montage(rows, path, bgc=(60,60,90), pad=6, label=True):
    W=max(sum(f.size[0]+pad for f in fr)+pad for _,fr in rows)
    H=sum(max(f.size[1] for f in fr)+pad+14 for _,fr in rows)+pad
    im=Image.new('RGBA',(W,H),bgc+(255,)); d=ImageDraw.Draw(im); y=pad
    for name,fr in rows:
        d.text((pad,y),name,fill=(255,255,255,255)); y+=14
        x=pad; h=max(f.size[1] for f in fr)
        for f in fr:
            im.alpha_composite(f,(x,y+h-f.size[1])); x+=f.size[0]+pad
        y+=h+pad
    im.save(path)
