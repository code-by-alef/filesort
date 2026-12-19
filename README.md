# FolderFlow

[![CI](https://github.com/code-by-alef/folderflow/actions/workflows/ci.yml/badge.svg)](https://github.com/code-by-alef/folderflow/actions/workflows/ci.yml)
[Português](#português) · [English](#english)

![Janela do FolderFlow com quatro arquivos fictícios e uma sugestão de nome para um conflito](assets/folderflow-preview.png)

## Português

FolderFlow organiza os arquivos diretamente em uma pasta do Windows por extensão. A prévia mostra os destinos e os conflitos antes da sua confirmação. A aplicação usa Python, Tkinter e operações nativas do Windows. O executável portátil é empacotado com PyInstaller.

### Usar no Windows

Quando a versão `v1.0.0` estiver disponível, baixe `FolderFlow.exe` na página de [releases](https://github.com/code-by-alef/folderflow/releases) e abra o executável. Ele roda sem instalação de Python. Confira o SHA-256 publicado com `Get-FileHash .\FolderFlow.exe -Algorithm SHA256`. O executável é distribuído sem assinatura digital.

1. Em **Browse**, selecione a pasta. Você também pode digitar o caminho e escolher **Preview**.
2. Revise a tabela. Para conflitos, escolha cancelar, ignorar os arquivos em conflito ou usar os nomes sugeridos.
3. Selecione **Organize files** e confirme. O resumo mostra quantos arquivos foram movidos e ignorados e quantos apresentaram erro.

No PowerShell, passar só a pasta faz uma simulação. Use `--apply` para pedir a movimentação. O programa sempre solicita confirmação antes de começar.

```powershell
.\FolderFlow.exe "Demo Downloads"
.\FolderFlow.exe "Demo Downloads" --apply --conflicts rename
```

Quando `Images/foto.JPG` já existe, a prévia pode sugerir `Images/foto_1.JPG`. A movimentação usa o destino previsto, preserva o que já existe e informa se o destino ficar ocupado depois da prévia. A classificação ignora maiúsculas e minúsculas na extensão.

| Categoria | Extensões |
| --- | --- |
| `Documents` | `.pdf`, `.txt`, `.doc`, `.docx` |
| `Images` | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp` |
| `Archives` | `.zip`, `.rar`, `.7z`, `.gz` |
| `Other` | Extensão ausente ou desconhecida |

Os arquivos de origem ficam no primeiro nível da pasta. Links e junções são bloqueados para movimentação. Em caso de falha parcial, os movimentos bem-sucedidos permanecem concluídos e as falhas são listadas. A versão 1.0 não oferece desfazer. Para experimentar, use uma pasta descartável com arquivos fictícios.

### Código-fonte, testes e build

Use Python 3.10 ou superior com Tcl/Tk para a janela. Execute na raiz do projeto. Para gerar o binário x64, prefira uma versão atualizada do Python x64. O build do CI usa a linha 3.13.

```powershell
python -B folderflow.py
python -B organizer.py "Demo Downloads"
python -B -m unittest discover -s tests -v
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
./scripts/build.ps1
python -B tests/smoke_windows.py dist/FolderFlow.exe
```

O build gera `FolderFlow.exe`, `FolderFlow.exe.sha256` e `FolderFlow-notices.zip` em `dist/`. A [licença MIT](LICENSE) cobre o código do FolderFlow. Os avisos de componentes distribuídos acompanham o executável.

## English

FolderFlow organizes files directly inside a Windows folder by extension. Preview destinations and conflicts before confirming a move. The app uses Python, Tkinter and native Windows file operations. PyInstaller packages the portable executable.

### Run on Windows

When `v1.0.0` is available, download `FolderFlow.exe` from the [Releases page](https://github.com/code-by-alef/folderflow/releases) and open it. It runs without a Python installation. Check the published SHA-256 with `Get-FileHash .\FolderFlow.exe -Algorithm SHA256`. The executable is distributed unsigned.

1. Choose **Browse** to select a folder, or enter its path and select **Preview**.
2. Review the table. Choose whether to cancel on conflicts, skip conflicting files, or use the suggested names.
3. Select **Organize files** and confirm. The summary shows how many files were moved, skipped, or affected by errors.

In PowerShell, passing a folder alone runs a preview. Use `--apply` to request moving files. FolderFlow still asks for confirmation before moving anything.

```powershell
.\FolderFlow.exe "Demo Downloads"
.\FolderFlow.exe "Demo Downloads" --apply --conflicts rename
```

When `Images/foto.JPG` exists, the preview can suggest `Images/foto_1.JPG`. FolderFlow uses the previewed destination, preserves existing files and reports destinations that became occupied after the preview. Extension matching is case-insensitive.

| Category | Extensions |
| --- | --- |
| `Documents` | `.pdf`, `.txt`, `.doc`, `.docx` |
| `Images` | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp` |
| `Archives` | `.zip`, `.rar`, `.7z`, `.gz` |
| `Other` | Missing or unknown extension |

Source files are limited to the selected folder's top level. Moves block links and junctions. If a file fails, completed moves remain in place and the app lists the failures. Version 1.0 does not offer undo. Use a disposable folder with synthetic files to try it out.

### Source, tests and build

Use Python 3.10 or later with Tcl/Tk for the desktop interface. Run the commands from the repository root. Prefer an up-to-date 64-bit Python for the Windows build. CI uses the Python 3.13 line.

```powershell
python -B folderflow.py
python -B organizer.py "Demo Downloads"
python -B -m unittest discover -s tests -v
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt
./scripts/build.ps1
python -B tests/smoke_windows.py dist/FolderFlow.exe
```

The build writes `FolderFlow.exe`, `FolderFlow.exe.sha256` and `FolderFlow-notices.zip` to `dist/`. The [MIT license](LICENSE) covers the FolderFlow code. Third-party notices accompany the executable.
