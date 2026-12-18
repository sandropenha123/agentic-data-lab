' Abre o app do Agentic Data Lab sem janela de terminal.
' O atalho criado por app\criar_atalho.ps1 chama este arquivo.
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
raiz = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
sh.CurrentDirectory = raiz
If Not fso.FolderExists(raiz & "\meu-progresso") Then fso.CreateFolder(raiz & "\meu-progresso")
sh.Run "cmd /c uv run --project labs app\servidor.py > meu-progresso\app-saida.log 2>&1", 0, False
