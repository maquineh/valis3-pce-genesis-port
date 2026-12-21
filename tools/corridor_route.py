"""Plan held jumps from the game support map for input-only tests."""

def plan(width,floor,name,spawn=32,margin=32):
    def height(x):
        return floor[(x+8)//8]
    paths={spawn:[]}
    for start in range(spawn,width-15,2):
        if start not in paths:
            continue
        if start>=width-margin:
            return width, paths[start],(start-spawn)//2
        for hold in (0,18,12,6,3,15,9,1):
            feet=height(start)
            vy=0
            for i in range(64):
                x=start+2*(i+1)
                if x>width-16:
                    break
                h=height(x)
                if not i and h and feet>h+8:
                    break
                vy=-18 if i<hold else min(24,vy+2)
                step=int(vy/4)
                dest=feet+(step or 1)
                if h and step>=0 and feet<=h+8 and (dest>=h or (not i and h<=feet+8)):
                    path=paths[start]+([((start-spawn)//2,hold)] if hold else [])
                    if x not in paths or len(path)<len(paths[x]):
                        paths[x]=path
                    break
                if dest<48:
                    break
                if dest>232:
                    break
                feet=dest
    raise ValueError((name,max(paths),list(floor[max(paths)//8-2:max(paths)//8+15])))
