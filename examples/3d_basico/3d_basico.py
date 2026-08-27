from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

angulo = 25.0


def Desenha():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    gluLookAt(4.0, 3.0, 6.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
    glColor3f(0.2, 0.55, 0.95)
    glRotatef(angulo, 0.0, 1.0, 0.0)
    glutWireTeapot(1.2)
    glutSwapBuffers()


def AlteraTamanhoJanela(w, h):
    glViewport(0, 0, w, max(1, h))
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45.0, w / max(1, h), 0.1, 100.0)


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(800, 650)
    glutCreateWindow(b"GLSketch - 3D basico")
    glEnable(GL_DEPTH_TEST)
    glutDisplayFunc(Desenha)
    glutReshapeFunc(AlteraTamanhoJanela)
    glutMainLoop()


if __name__ == "__main__":
    main()
