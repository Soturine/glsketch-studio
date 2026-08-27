from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

x1, y1 = 20.0, 30.0
xstep, ystep = 2.0, 1.5
largura, altura = 42.0, 28.0
windowWidth, windowHeight = 160.0, 100.0


def Desenha():
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glClear(GL_COLOR_BUFFER_BIT)
    glPushMatrix()
    glTranslatef(x1, y1, 0.0)
    # <glsketch-object id="classroom-flag" name="Bandeira" type="rectangle">
    glColor3f(0.12, 0.55, 0.95)
    glBegin(GL_QUADS)
    glVertex2f(0.0, 0.0)
    glVertex2f(42.0, 0.0)
    glVertex2f(42.0, 28.0)
    glVertex2f(0.0, 28.0)
    glEnd()
    # </glsketch-object>
    glPopMatrix()
    glutSwapBuffers()


def Timer(value):
    global x1, y1, xstep, ystep
    next_x, next_y = x1 + xstep, y1 + ystep
    if next_x < 0.0 or next_x + largura > windowWidth:
        xstep = -xstep
        next_x = max(0.0, min(windowWidth - largura, x1 + xstep))
    if next_y < 0.0 or next_y + altura > windowHeight:
        ystep = -ystep
        next_y = max(0.0, min(windowHeight - altura, y1 + ystep))
    x1, y1 = next_x, next_y
    glutPostRedisplay()
    glutTimerFunc(33, Timer, 1)


def AlteraTamanhoJanela(w, h):
    global windowWidth, windowHeight
    windowWidth, windowHeight = float(w), float(max(1, h))
    glViewport(0, 0, w, max(1, h))
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(0.0, windowWidth, 0.0, windowHeight)


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
    glutInitWindowSize(900, 600)
    glutCreateWindow(b"GLSketch - Bandeira animada")
    glutDisplayFunc(Desenha)
    glutReshapeFunc(AlteraTamanhoJanela)
    glutTimerFunc(33, Timer, 1)
    glClearColor(1.0, 1.0, 1.0, 1.0)
    glutMainLoop()


if __name__ == "__main__":
    main()
