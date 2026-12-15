import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bl, car, hero
from mathutils import Matrix, Vector as V
sc = bl.reset(); bl.render_setup(540, 960, samples=64)
bl.world((.55, .58, .65), .35)
bl.prim('plane', 'floor', scale=(20, 20, 1), m=bl.mat('fl', (.5, .5, .5), .5))
root, M = car.build('Car', Matrix.Rotation(math.radians(25), 4, 'Z'))
hero.build('Hero', root.matrix_world @ Matrix.Translation((-.3, .38, .45)) @ Matrix.Scale(.88, 4) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'), hero.P(hero.SEATED, brow=.6, look=(.4, 0)))
bl.light('AREA', (3, -4, 5), 900, size=4, target=(0, 0, .8))
bl.light('AREA', (-4, 3, 3), 250, (.7, .8, 1), size=4, target=(0, 0, .8))
bl.camera((3.5, 6.5, 2.0), (0, 0, .7), lens=35)
bl.render(sys.argv[-1])
