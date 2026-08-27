from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

objeto_x, objeto_y = 50.0, 50.0
mouse_x, mouse_y = 0, 0


def Desenha():
    glClear(GL_COLOR_BUFFER_BIT)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glPushMatrix()
    glTranslatef(objeto_x, objeto_y, 0.0)
    # <glsketch-object id="classroom-interactive" name="Objeto interativo" type="rectangle">
    glColor3f(0.18, 0.52, 0.96)
    glBegin(GL_QUADS)
    glVertex2f(-8.0, -8.0)
    glVertex2f(8.0, -8.0)
    glVertex2f(8.0, 8.0)
    glVertex2f(-8.0, 8.0)
    glEnd()
    # </glsketch-object>
    glPopMatrix()
    glFlush()


def TeclasEspeciais(key, x, y):
    global objeto_x, objeto_y
    if key == GLUT_KEY_LEFT:
        objeto_x = max(8.0, objeto_x - 3.0)
    elif key == GLUT_KEY_RIGHT:
        objeto_x = min(92.0, objeto_x + 3.0)
    elif key == GLUT_KEY_UP:
        objeto_y = min(92.0, objeto_y + 3.0)
    elif key == GLUT_KEY_DOWN:
        objeto_y = max(8.0, objeto_y - 3.0)
    glutPostRedisplay()


def GerenciaMouse(button, state, x, y):
    global objeto_x, objeto_y
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        objeto_x, objeto_y = float(x), float(600 - y)
        glutPostRedisplay()


def MovimentoMouse(x, y):
    global objeto_x, objeto_y
    objeto_x, objeto_y = float(x), float(600 - y)
    glutPostRedisplay()


def MovimentoPassivo(x, y):
    global mouse_x, mouse_y
    mouse_x, mouse_y = x, 600 - y


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB)
    glutInitWindowSize(900, 600)
    glutCreateWindow(b"GLSketch - Teclado e mouse")
    gluOrtho2D(0.0, 100.0, 0.0, 100.0)
    glutDisplayFunc(Desenha)
    glutSpecialFunc(TeclasEspeciais)
    glutMouseFunc(GerenciaMouse)
    glutMotionFunc(MovimentoMouse)
    glutPassiveMotionFunc(MovimentoPassivo)
    glutMainLoop()


if __name__ == "__main__":
    main()
