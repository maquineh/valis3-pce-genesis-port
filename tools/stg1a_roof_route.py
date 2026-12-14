"""Controller-only route for the US disc, starting from the title menu."""
ROOF_EVENTS = ['2540:right:2893', '2790:up:400', '2580:a:1', '2600:b:10', '5378:up:20']
ROOF_EVENTS += [f'{f}:b:19' for f in (4312, 4484, 4676, 4740, 4804, 4868)]
ROOF_EVENTS += [f'{f}:{k}:1' for f in (5194, 5268) for k in ('down', 'b')]
# Base sword deals 3 HP per charge. Close the gap after each teleport.
ROOF_EVENTS += ['5442:down:1180','6622:left:12','6634:down:563',
                '7197:left:10','7207:down:190']
ROOF_EVENTS += [f'{f}:a:1' for f in range(5445, 7400, 48)]
