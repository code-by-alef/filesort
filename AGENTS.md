# Instruções do FolderFlow

- Preserve a simulação como padrão da CLI. Exija confirmação para mover arquivos no Windows e mantenha as garantias contra sobrescrita e redirecionamento. O [README](README.md) documenta o comportamento e o build.
- Use Python 3.10 ou superior e biblioteca padrão em execução. `folderflow.py` abre a interface sem argumentos e direciona argumentos à CLI. `organizer.py` concentra a prévia e a execução. `desktop.py` usa Tkinter e `windows_files.py` implementa a movimentação segura no Windows.
- Rode `python -B -m unittest discover -s tests -v`. Use dados fictícios e pastas temporárias. Teste o binário com `python -B tests/smoke_windows.py dist/FolderFlow.exe`.
- Escreva código e Conventional Commits em inglês. Mantenha o README em português e inglês. Use branches específicas e PRs, com merge após autorização explícita do proprietário para a revisão apresentada. A CI de PR tem acesso de leitura e gera artefatos de teste.
- Mantenha caminhos pessoais e registros privados fora do repositório. Consulte [SECURITY.md](SECURITY.md) para relatos de segurança.
