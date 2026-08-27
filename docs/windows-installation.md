# Instalação no Windows

## Repositório de desenvolvimento

Abra `run-windows.cmd`. Se necessário, ele cria `.venv`, instala as dependências e registra o projeto com `pip install -e .`. A cada execução, confirma novamente o vínculo editável antes de iniciar `pythonw -m glsketch`; mudanças em `src/glsketch` aparecem sem reinstalar o pacote.

Para preparar explicitamente:

```bat
install-windows.cmd
```

## Recuperar uma `.venv` antiga

Execute novamente `install-windows.cmd`. Se o ambiente estiver corrompido, renomeie `.venv` como backup e execute o instalador para criar outro ambiente; apague o backup somente depois de validar seus dados.

Confira **Ajuda → Sobre o GLSketch Studio**: a janela informa a versão instalada, autoria Soturine, modo de execução, Python, Qt e renderer OpenGL.

## Usuário final

Na release GitHub, extraia `GLSketchStudio-Windows-x64.zip` e execute `GLSketchStudio.exe`; esse pacote não depende da `.venv` do repositório. O executável inclui a raposa do GLSketch na janela, taskbar e metadados do binário.
