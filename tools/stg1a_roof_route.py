"""Controller-only route for the US disc, starting from the title menu."""


def approach(*, pickups=False, stop=5463):
    # The first beetle now pushes the player back for 31 updates. The
    # pickup route takes an extra jump and slides later at the second sign.
    jumps = (4312,4513,4705,4769,4833,4897) if pickups else (4312,4514,4706,4770,4834,4898)
    slides = (5223,5327) if pickups else (5224,5298)
    up = 5437 if pickups else 5408
    events = [f'2540:right:{stop-2540}', '2790:up:400', '2580:a:1', '2600:b:10', f'{up}:up:20']
    events += [f'{f}:b:19' for f in jumps]
    events += [f'{f}:{k}:1' for f in slides for k in ('down', 'b')]
    return events


ROOF_EVENTS = approach()
# Base sword deals 3 HP per charge. Close the gap after each teleport.
ROOF_EVENTS += ['5472:down:1180','6652:left:12','6664:down:563',
                '7227:left:10','7237:down:190']
ROOF_EVENTS += [f'{f}:a:1' for f in range(5475, 7430, 48)]


def pal_roof():
    events=['2540:right:1260','2790:up:400','2580:a:1','2600:b:10']
    def at(n):
        return 3891+round((n-4161)*5/6)
    events.append(f'3851:right:{at(5463)-3851}')
    for event in ROOF_EVENTS[4:]:
        n,key,length=event.split(':')
        n=int(n)
        events.append(f'{at(n)}:{key}:{max(1,at(n+int(length))-at(n))}')
    return events
