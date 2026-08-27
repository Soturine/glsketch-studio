# Sincronização bidirecional

Na v1.2.0, propriedades numéricas, rotação pelas zonas externas das quinas ou em vertex mode e estilos continuam seguindo `Canvas → Scene → Code`. Alterações suportadas em `glColor3f`, `glVertex*`, `glRotatef` e transformações seguem `Code → Parser AST → Scene → Canvas`.

O `SynchronizationController` coordena quatro origens (`CANVAS`, `CODE`, `PROPERTIES`, `LOAD`) e mantém uma cópia da última cena válida. Alterações do canvas atualizam somente blocos identificados no texto; alterações do editor passam por `ast.parse` após debounce de 350 ms.

```text
Canvas → Scene → patch de blocos → Código
Código → AST seguro → Scene válida → Canvas
                     └ erro → última Scene válida
```

Não há `eval` nem `exec`. Durante código temporariamente inválido, o editor mostra linha, coluna e mensagem, enquanto o canvas continua renderizando o último estado válido. Quando o texto volta a ser válido, a atualização é aplicada como uma única transação.

Marcadores `glsketch-object` associam identidade e intervalo de linhas a cada objeto. Texto fora deles é preservado. Blocos desconhecidos são classificados como “somente código”; erros são destacados sem traceback na interface.

Move, resize, rotação central, flip, edição de vértice e fechamento de path atualizam o mesmo objeto e regeneram seu bloco. O padrão de pivô com duas `glTranslatef` é reimportado sem converter uma rotação em órbita ao redor da origem.
