"""Offline parser and comparison checks with synthetic geometry."""
import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from paths import geometry, replay, inventory, check, write


def atom(kind, key, ticket, value):
    head = dict(type=kind, ticket=ticket)
    if key:
        head['id'] = key
    return json.dumps(head)+'||'+(json.dumps(value) if value else '')+'|\n'


def doc(client):
    return atom('DOCHEAD',None,1,dict(docType='PCB',client=client,uuid='test'))


class Paths(unittest.TestCase):
    def test_revision(self):
        paths, rules = inventory()
        self.assertEqual((len(paths),len(rules)),(167,126))
        self.assertEqual(paths['PCIE0_TXP'][1:4],('C2701','SSD_TXP','J2701.49'))
        self.assertEqual(paths['C_DP_SOC'][3],'J2201.A6/B6')
        self.assertEqual(sum(n.startswith('LP4X_') for n in paths),68)
        self.assertEqual(sum(bool(v[1]) for v in paths.values()),87)

    def test_geometry(self):
        a=dict(startX=0,startY=0,endX=3,endY=4,width=4,netName='A',layerId=1)
        b=dict(a,angle=-180,arcType='DOT',layerId=15)
        via=dict(centerX=3,centerY=4,holeDiameter=8,viaDiameter=16,netName='A')
        data=doc('b')+atom('LINE','x',2,a)+atom('VIA','y',3,via)+atom('ARC','z',4,b)
        data+=doc('a')+atom('LINE','x',2,dict(a,endX=8))+atom('LINE','old',1,a)+atom('LINE','old',3,None)
        rows=geometry(replay(data.encode()))
        self.assertEqual(len(rows),3)
        self.assertAlmostEqual(rows[0][8],5)
        self.assertEqual(rows[1][9],8)
        self.assertAlmostEqual(rows[2][8],math.pi*2.5)
        self.assertEqual(geometry(replay(doc('a').encode())),[])
        with self.assertRaises(ValueError):
            geometry([('ARC',dict(b,arcType='CENT'))])

    def test_limits(self):
        paths={'LP4X_A':(10,), 'LP4X_B':(5,), 'X':(11,)}
        rules=[('pair','LP4X_A','LP4X_B',5),('pair','X','LP4X_B',6)]
        self.assertEqual(next(check(paths,rules,None,'hash'))[-1],'unmeasured')
        with TemporaryDirectory() as d:
            m=Path(d)/'review.csv'
            write(m,'pcb_sha256 path planar_mil used_via_mil series_mil',
                  [('hash',n,150,10,0) for n in paths])
            self.assertEqual([r[-1] for r in check(paths,rules,m,'hash')],['within_screen','review'])
            with self.assertRaises(ValueError):
                list(check(paths,rules,m,'wrong'))

if __name__=='__main__':
    unittest.main()
