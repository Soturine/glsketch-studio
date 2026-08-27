from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

angulo = 0.0
posicao_x = 0.0


def DesenhaObjeto():
    glBegin(GL_TRIANGLES)
    glVertex2f(-0.5, -0.4)
    glVertex2f(0.5, -0.4)
    glVertex2f(0.0, 0.5)
    glEnd()


def Desenha():
    glClear(GL_COLOR_BUFFER_BIT)
    glViewport(0, 0, 450, 600)
    glLoadIdentity()
    glRotatef(angulo, 0.0, 0.0, 1.0)
    glColor3f(0.95, 0.45, 0.15)
    DesenhaObjeto()
    glViewport(450, 0, 450, 600)
    glLoadIdentity()
    glTranslatef(posicao_x, 0.0, 0.0)
    glColor3f(0.15, 0.50, 0.95)
    DesenhaObjeto()
    glutSwapBuffers()


def Timer(value):
    global angulo
    angulo = (angulo + 2.0) % 360.0
    glutPostRedisplay()
    glutTimerFunc(33, Timer, 1)


def Teclado(key, x, y):
    global posicao_x
    if key == b"a":
        posicao_x = max(-0.5, posicao_x - 0.05)
    elif key == b"d":
        posicao_x = min(0.5, posicao_x + 0.05)
    glutPostRedisplay()


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB)
    glutInitWindowSize(900, 600)
    glutCreateWindow(b"GLSketch - Duas viewports")
    glutDisplayFunc(Desenha)
    glutKeyboardFunc(Teclado)
    glutTimerFunc(33, Timer, 1)
    glutMainLoop()


if __name__ == "__main__":
    main()
