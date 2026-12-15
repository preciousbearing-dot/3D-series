import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bl, hero
from mathutils import Matrix, Vector as V
sc = bl.reset(); bl.render_setup(540, 960, samples=64)
bl.world((.6, .6, .65), .25)
fl = bl.prim('plane', 'floor', scale=(10, 10, 1), m=bl.mat('fl', (.7, .68, .66), .6))
hero.build('A', Matrix.Translation((-.45, 0, .92)) @ Matrix.Rotation(math.radians(-15), 4, 'Z'), hero.P(hero.STAND, brow=.3, look=(.3, .1)))
hero.build('B', Matrix.Translation((.45, 0, .92)) @ Matrix.Rotation(math.radians(35), 4, 'Z'), hero.P(hero.STAND, mouth=.6, brow=1.0, head=(.2, .05, 0)))
bl.light('AREA', (2, 3, 4), 250, size=3, target=(0, 0, 1))
bl.light('AREA', (-3, 2, 2), 150, (.7, .8, 1), size=3, target=(0, 0, 1))
bl.camera((0, 4.2, 1.15), (0, 0, .95), lens=50)
bl.render(sys.argv[-1])
