"""Validate STG2A SAT entries and free-flight motion from test_waterfall.py."""
import argparse
import csv
from pathlib import Path


def rows(path):
    with path.open() as stream:
        for row in csv.reader(stream):
            if row and not row[0].startswith('#'):
                yield list(map(int,row))


def check(folder):
    route={r[0]:r for r in rows(folder/'route.csv')}
    phases={3:set(),7:set()}
    hits=air=contacts=0
    previous=None
    for n,scene,age,vy,y,size,tile,x,y2,size2,tile2,x2 in rows(folder/'hurt.csv'):
        last=924 if scene==3 else 1400
        if age<30:
            base=992 if age<6 else 1456 if age<12 else last if age<18 else last+16
            assert tile&0xf7ff==0xe000|base,(n,age,hex(tile))
            assert size==(0x0f01 if age<6 else 0x0f04)
            assert bool(y)==bool(age&2),(n,age,y)
            if age<6:
                assert (x2,y2,size2,tile2)==(x,y+32 if y else 0,0x0d04,tile+16)
            phases[scene].add(age)
        if not age:
            hits+=1
        elif previous and previous[0]+1==n:
            _,old=previous
            feet,ground=route[n][3:5]
            if ground:
                center=route[n][2]+8
                if scene==3 and 1648<=center<1776 and 144<=feet<=208:
                    assert feet==144+(center-1648)//2,(n,center,feet)
                if scene==7 and 96<=center<224 and 1888<=feet<=1952:
                    assert feet==1951-(center-96)//2,(n,center,feet)
                if not route[n-1][4]:
                    contacts+=1
            if not ground and feet>92:
                expected=min(20,old+2) or 2
                assert vy==expected and feet-route[n-1][3]==expected//4,(n,feet,vy,old)
                air+=1
        previous=n,vy
    assert all(p==set(range(30)) for p in phases.values())
    assert hits and air
    print(folder,hits,'hits,',air,'airborne steps,',contacts,'landings, both pose sequences verified')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders',nargs='+',type=Path)
    for folder in parser.parse_args().folders:
        check(folder)
