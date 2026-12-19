# Organizador de arquivos / File Organizer

[Português](#português) · [English](#english)

## Português

Veja como os arquivos diretamente em uma pasta seriam agrupados por extensão. A ferramenta funciona em modo de simulação e deixa os arquivos e diretórios intactos.

### Executar

Requer Python 3.10 ou superior. Abra o terminal na pasta do projeto. No PowerShell, informe o caminho da pasta como argumento. Se Downloads estiver em outro local, use o caminho que aparece no Explorador de Arquivos.

```powershell
python -B organizer.py "$env:USERPROFILE\Downloads"
```

| Diretório previsto | Extensões |
| --- | --- |
| `Documents` | `.pdf`, `.txt`, `.doc`, `.docx` |
| `Images` | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp` |
| `Archives` | `.zip`, `.rar`, `.7z`, `.gz` |
| `Other` | Extensões desconhecidas ou ausentes |

A classificação trata maiúsculas e minúsculas da mesma forma e preserva o nome original. A busca pelos arquivos de origem se limita à pasta informada. Quando já existe um arquivo no destino, a prévia mostra as opções de usar outro nome, interromper ou substituir em uma futura execução. Ela recomenda um nome disponível com `_1`, `_2` e seguintes e continua listando os arquivos.

### Exemplo e testes

O exemplo abaixo cria uma pasta temporária com uma imagem na origem e outra com o mesmo nome no destino. A prévia deve sugerir `Images/foto_1.JPG`. O segundo comando roda os testes automatizados em pastas temporárias.

```powershell
python -B -c "from pathlib import Path; import subprocess, sys, tempfile; tmp = tempfile.TemporaryDirectory(); folder = Path(tmp.name); (folder / 'Images').mkdir(); (folder / 'foto.JPG').touch(); (folder / 'Images' / 'foto.JPG').touch(); subprocess.run([sys.executable, '-B', 'organizer.py', str(folder)], check=True); tmp.cleanup()"
python -B -m unittest discover -s tests -v
```

## English

Preview how files directly inside a folder would be grouped by extension. The tool runs in preview mode and leaves files and directories intact.

### Run

Requires Python 3.10 or later. Open a terminal in the project folder. In PowerShell, pass the folder path as an argument. If your Downloads folder is elsewhere, use the path shown in File Explorer.

```powershell
python -B organizer.py "$env:USERPROFILE\Downloads"
```

| Predicted directory | Extensions |
| --- | --- |
| `Documents` | `.pdf`, `.txt`, `.doc`, `.docx` |
| `Images` | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp` |
| `Archives` | `.zip`, `.rar`, `.7z`, `.gz` |
| `Other` | Unknown or missing extensions |

Extension matching is case-insensitive and preserves the original filename. The scan for source files stays within the specified folder. If the destination already contains a file, the preview offers to use another name, stop, or replace the existing file in a future run. It recommends an available name using `_1`, `_2`, and so on, then continues listing the remaining files.

### Example and tests

This example creates a temporary folder with an image and a destination file of the same name. The preview should suggest `Images/foto_1.JPG`. The second command runs the automated tests in temporary folders.

```powershell
python -B -c "from pathlib import Path; import subprocess, sys, tempfile; tmp = tempfile.TemporaryDirectory(); folder = Path(tmp.name); (folder / 'Images').mkdir(); (folder / 'foto.JPG').touch(); (folder / 'Images' / 'foto.JPG').touch(); subprocess.run([sys.executable, '-B', 'organizer.py', str(folder)], check=True); tmp.cleanup()"
python -B -m unittest discover -s tests -v
```
