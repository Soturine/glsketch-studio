from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

mouse_x, mouse_y = 0, 0


def EscreveTexto(texto, x, y):
    glRasterPos2f(x, y)
    for caractere in texto:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(caractere))


def Desenha():
    glClear(GL_COLOR_BUFFER_BIT)
    glColor3f(0.1, 0.2, 0.35)
    EscreveTexto(f"Mouse: {mouse_x}, {mouse_y}", 10.0, 90.0)
    glFlush()


def MovimentoPassivo(x, y):
    global mouse_x, mouse_y
    mouse_x, mouse_y = x, 600 - y
    glutPostRedisplay()


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB)
    glutInitWindowSize(900, 600)
    glutCreateWindow(b"GLSketch - Texto e mouse")
    gluOrtho2D(0.0, 900.0, 0.0, 600.0)
    glutDisplayFunc(Desenha)
    glutPassiveMotionFunc(MovimentoPassivo)
    glutMainLoop()


if __name__ == "__main__":
    main()
