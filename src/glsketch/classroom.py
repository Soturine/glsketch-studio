from __future__ import annotations

from textwrap import dedent


def _clean(source: str) -> str:
    return dedent(source).strip() + "\n"


CLASSROOM_EXAMPLES = {
    "Bandeira animada": _clean(
        """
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
        """
    ),
    "Interação — teclado e mouse": _clean(
        """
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
        """
    ),
    "Duas viewports": _clean(
        """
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
        """
    ),
    "Texto e coordenadas do mouse": _clean(
        """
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
        """
    ),
    "Menu GLUT": _clean(
        """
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
        """
    ),
    "3D básico — experimental": _clean(
        """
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
        """
    ),
}

CLASSROOM_NAMES = tuple(CLASSROOM_EXAMPLES)

CLASSROOM_EXAMPLE_SLUGS = {
    "Bandeira animada": "bandeira_animada",
    "Interação — teclado e mouse": "interacao_teclado_mouse",
    "Duas viewports": "duas_viewports",
    "Texto e coordenadas do mouse": "texto_mouse",
    "Menu GLUT": "menu_glut",
    "3D básico — experimental": "3d_basico",
}


def classroom_code(name: str) -> str:
    try:
        return CLASSROOM_EXAMPLES[name]
    except KeyError as error:
        raise ValueError(f"Exemplo acadêmico desconhecido: {name}") from error
