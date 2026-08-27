from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys

cor = [0.18, 0.52, 0.96]
primitiva = GL_TRIANGLES


def Desenha():
    glClear(GL_COLOR_BUFFER_BIT)
    glColor3f(*cor)
    if primitiva == GL_LINE_LOOP:
        glBegin(GL_LINE_LOOP)
        glVertex2f(-0.6, -0.4)
        glVertex2f(0.6, -0.4)
        glVertex2f(0.0, 0.6)
        glEnd()
    else:
        # <glsketch-object id="classroom-menu" name="Triângulo do menu" type="triangle">
        glColor3f(0.18, 0.52, 0.96)
        glBegin(GL_TRIANGLES)
        glVertex2f(-0.6, -0.4)
        glVertex2f(0.6, -0.4)
        glVertex2f(0.0, 0.6)
        glEnd()
        # </glsketch-object>
    glFlush()


def EscolheCor(opcao):
    global cor
    cor = [1.0, 0.2, 0.2] if opcao == 1 else [0.2, 0.5, 1.0]
    glutPostRedisplay()


def EscolhePrimitiva(opcao):
    global primitiva
    primitiva = GL_TRIANGLES if opcao == 1 else GL_LINE_LOOP
    glutPostRedisplay()


def CriaMenus():
    cores = glutCreateMenu(EscolheCor)
    glutAddMenuEntry("Vermelho", 1)
    glutAddMenuEntry("Azul", 2)
    formas = glutCreateMenu(EscolhePrimitiva)
    glutAddMenuEntry("Triângulo", 1)
    glutAddMenuEntry("Contorno", 2)
    glutCreateMenu(lambda opcao: None)
    glutAddSubMenu("Cores", cores)
    glutAddSubMenu("Primitivas", formas)
    glutAttachMenu(GLUT_RIGHT_BUTTON)


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB)
    glutInitWindowSize(700, 600)
    glutCreateWindow(b"GLSketch - Menu GLUT")
    glutDisplayFunc(Desenha)
    CriaMenus()
    glutMainLoop()


if __name__ == "__main__":
    main()
