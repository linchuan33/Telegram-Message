#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
[Setup]
AppId={{73F4999B-C793-4DD0-8C3C-FF5F4AD0CD13}
AppName=Telegram 轮播助手
AppVersion={#AppVersion}
AppPublisher=Telegram Rotator
DefaultDirName={localappdata}\Programs\TelegramRotator
DefaultGroupName=Telegram 轮播助手
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\release
OutputBaseFilename=TelegramRotator-Setup-{#AppVersion}-win64
SetupIconFile=app.ico
UninstallDisplayIcon={app}\TelegramRotator.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no
SetupMutex=TelegramRotatorInstaller
[Languages]
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; Flags: checkedonce
[Files]
Source: "..\dist\TelegramRotator\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Telegram 轮播助手"; Filename: "{app}\TelegramRotator.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Telegram 轮播助手"; Filename: "{app}\TelegramRotator.exe"; Tasks: desktopicon; WorkingDir: "{app}"
[Run]
Filename: "{app}\TelegramRotator.exe"; Description: "启动 Telegram 轮播助手"; Flags: nowait postinstall skipifsilent
; User data in LocalAppData\TelegramRotator\data is intentionally preserved on uninstall.
