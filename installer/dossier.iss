; The Windows installer of Dossier (Inno Setup 6): the one-folder build (dist\dossier\, built with DOSSIER_BUILD=folder) into the user's
; own programs folder, with a Start menu entry. The one-folder build starts in about a second; the one-file dossier.exe unpacks itself at
; every start and takes over three (comparison review 2026-11-05, card 2), so it stays the portable download only.
;
; Build:   build_installer.bat (it builds the folder too and passes /DUpdateContract), or by hand:
;          iscc /DAppRelease=0.8 /DAppBuild=2026-11-07#01 /DUpdateContract=<python -m redactor_common.release contract-path> installer\dossier.iss
; Output:  dist\dossier-setup.exe
;
; Per user, no administrator rights: %LOCALAPPDATA%\Programs\Dossier. Updating goes through the family's update framework
; (redactor_common docs/update-framework.md): its installer contract, included at the end, writes {app}\update-channel =
; windows-installer, so Help > Check for Updates runs the new dossier-setup.exe the release's update-manifest.json names, silently with
; /relaunch=yes, and the contract starts Dossier again. Copies from before the contract (0.7 and older) pass /RESTARTAPP=1, which the
; contract honours too. Settings are not here but in the user's AppData (dossier.ini), so uninstalling leaves them, and a new install
; finds them again.

#ifndef AppRelease
  #define AppRelease "0.0"
#endif
#ifndef AppBuild
  #define AppBuild "0000-00-00#00"
#endif
#ifndef UpdateContract
  #error Pass /DUpdateContract (build_installer.bat does: python -m redactor_common.release contract-path)
#endif

; The family's installer contract (included at the end): starting Dossier again after an update, update-channel, and waiting until a
; running Dossier has let go of its exe before files are replaced. Before that it asks every running Dossier to close itself, saving its
; panels as Ctrl+Q does (`dossier --quit`, build 2026-11-20#08 on); an older installed copy does not know --quit (it would open a window),
; so it is asked only when InstalledKnowsQuit says the installed build is new enough.
#define UpdateExe "dossier.exe"
#define UpdateQuitArgs "--quit"
#define UpdateQuitCheck "InstalledKnowsQuit"

[Setup]
AppId={{C61A77AD-D4A2-44EB-8CFB-B15A58A735F3}
AppName=Dossier
AppVersion={#AppRelease} (build {#AppBuild})
AppVerName=Dossier {#AppRelease}
AppPublisher=Erlbon
AppPublisherURL=https://github.com/Erlbon/dossier
AppSupportURL=https://github.com/Erlbon/dossier/issues
AppUpdatesURL=https://github.com/Erlbon/dossier/releases
VersionInfoVersion=0.0.0.0
VersionInfoProductTextVersion={#AppRelease} (build {#AppBuild})
PrivilegesRequired=lowest
DefaultDirName={autopf}\Dossier
DefaultGroupName=Dossier
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\dossier.exe
UninstallDisplayName=Dossier
SetupIconFile=..\dossier\gui\appicon\dossier.ico
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=dossier-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
ChangesEnvironment=yes

[Tasks]
Name: "desktopicon"; Description: "A shortcut on the desktop"; GroupDescription: "Shortcuts:"; Flags: unchecked
Name: "addtopath"; Description: "Add Dossier to PATH, so ""dossier ls"", ""dossier find"" and the other commands work in any terminal"; GroupDescription: "Command line:"; Flags: unchecked
Name: "offerpictures"; Description: "Offer Dossier's picture viewer for pictures (jpg, png, gif, webp, bmp, tiff, heic, svg)"; GroupDescription: "Open With:"
Name: "offertext"; Description: "Offer Dossier's notepad for text files (txt, md, log, ini, cfg, json, xml, yaml, csv, ps1, inf)"; GroupDescription: "Open With:"
Name: "offerdocuments"; Description: "Offer Dossier's document viewer for documents (docx, doc, odt, rtf, epub)"; GroupDescription: "Open With:"; Flags: unchecked
Name: "offersheets"; Description: "Offer Dossier's spreadsheet viewer for spreadsheets (xlsx, xls, ods, csv, tsv, sqlite)"; GroupDescription: "Open With:"; Flags: unchecked
Name: "offerpdf"; Description: "Offer Dossier's PDF viewer for PDF files"; GroupDescription: "Open With:"; Flags: unchecked

[Registry]
; Dossier in Windows' "Open with" (card 69C), per user (HKCU, no administrator rights): the same keys and values as
; dossier/core/file_associations.py writes for Settings > Opening Files; tests/test_installer.py keeps the two equal. Only an offer: Windows
; leaves "Always" to the user (Settings > Default apps), and his own choice is never touched. Uninstalling deletes what was written here.
Root: HKCU; Subkey: "Software\Classes\Dossier.Picture"; ValueType: string; ValueName: ""; ValueData: "Dossier Picture Viewer"; Flags: uninsdeletekey; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Dossier.Picture"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Dossier Picture Viewer"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Dossier.Picture\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Dossier.Picture\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" view ""%1"""; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Dossier.Text"; ValueType: string; ValueName: ""; ValueData: "Dossier Notepad"; Flags: uninsdeletekey; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Dossier.Text"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Dossier Notepad"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Dossier.Text\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Dossier.Text\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" edit ""%1"""; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Dossier.Document"; ValueType: string; ValueName: ""; ValueData: "Dossier Document Viewer"; Flags: uninsdeletekey; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Dossier.Document"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Dossier Document Viewer"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Dossier.Document\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Dossier.Document\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" view ""%1"""; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Dossier.Sheet"; ValueType: string; ValueName: ""; ValueData: "Dossier Spreadsheet Viewer"; Flags: uninsdeletekey; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Dossier.Sheet"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Dossier Spreadsheet Viewer"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Dossier.Sheet\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Dossier.Sheet\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" view ""%1"""; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Dossier.PDF"; ValueType: string; ValueName: ""; ValueData: "Dossier PDF Viewer"; Flags: uninsdeletekey; Tasks: offerpdf
Root: HKCU; Subkey: "Software\Classes\Dossier.PDF"; ValueType: string; ValueName: "FriendlyTypeName"; ValueData: "Dossier PDF Viewer"; Tasks: offerpdf
Root: HKCU; Subkey: "Software\Classes\Dossier.PDF\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offerpdf
Root: HKCU; Subkey: "Software\Classes\Dossier.PDF\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" view ""%1"""; Tasks: offerpdf
; the program's own entry, shared by all groups (the key goes with the uninstall)
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Dossier"; Flags: uninsdeletekey; Tasks: offerpictures offertext offerdocuments offersheets offerpdf
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"",0"; Tasks: offerpictures offertext offerdocuments offersheets offerpdf
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\dossier.exe"" open ""%1"""; Tasks: offerpictures offertext offerdocuments offersheets offerpdf
; pictures: each extension lists the ProgID, and the program lists the type as supported
Root: HKCU; Subkey: "Software\Classes\.jpg\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.jpeg\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.png\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.gif\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.webp\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.bmp\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.tif\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.tiff\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.heic\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\.svg\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Picture"; Flags: uninsdeletevalue; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".jpg"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".jpeg"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".png"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".gif"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".webp"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".bmp"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".tif"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".tiff"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".heic"; Tasks: offerpictures
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".svg"; Tasks: offerpictures
; text files
Root: HKCU; Subkey: "Software\Classes\.txt\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.md\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.log\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.ini\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.cfg\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.json\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.xml\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.yaml\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.yml\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.csv\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.ps1\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\.inf\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Text"; Flags: uninsdeletevalue; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".txt"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".md"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".log"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".ini"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".cfg"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".json"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".xml"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".yaml"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".yml"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".csv"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".ps1"; Tasks: offertext
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".inf"; Tasks: offertext
; documents
Root: HKCU; Subkey: "Software\Classes\.docx\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Document"; Flags: uninsdeletevalue; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\.doc\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Document"; Flags: uninsdeletevalue; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\.odt\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Document"; Flags: uninsdeletevalue; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\.rtf\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Document"; Flags: uninsdeletevalue; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\.epub\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Document"; Flags: uninsdeletevalue; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".docx"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".doc"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".odt"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".rtf"; Tasks: offerdocuments
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".epub"; Tasks: offerdocuments
; spreadsheets
Root: HKCU; Subkey: "Software\Classes\.xlsx\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.xls\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.ods\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.csv\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.tsv\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.sqlite\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\.sqlite3\OpenWithProgids"; ValueType: none; ValueName: "Dossier.Sheet"; Flags: uninsdeletevalue; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".xlsx"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".xls"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".ods"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".csv"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".tsv"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".sqlite"; Tasks: offersheets
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".sqlite3"; Tasks: offersheets
; PDF
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: none; ValueName: "Dossier.PDF"; Flags: uninsdeletevalue; Tasks: offerpdf
Root: HKCU; Subkey: "Software\Classes\Applications\dossier.exe\SupportedTypes"; ValueType: none; ValueName: ".pdf"; Tasks: offerpdf

[Files]
Source: "..\dist\dossier\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\CHANGELOG.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\CREDITS.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; AppUserModelID: the taskbar id Dossier gives its windows (set_app_id in gui/app.py). Without it on the shortcut, Windows cannot tie the
; taskbar button to the shortcut and shows a blank program icon instead of Dossier's.
Name: "{autoprograms}\Dossier"; Filename: "{app}\dossier.exe"; AppUserModelID: "Erlbon.Dossier"
Name: "{autodesktop}\Dossier"; Filename: "{app}\dossier.exe"; Tasks: desktopicon; AppUserModelID: "Erlbon.Dossier"

[Run]
Filename: "{app}\dossier.exe"; Description: "Start Dossier"; Flags: nowait postinstall skipifsilent

[InstallDelete]
; a copy installed before the one-folder build had the one-file exe; its leftovers of an update go
Type: files; Name: "{app}\dossier.exe.old"

[UninstallDelete]
; what Help > Check for Updates leaves beside the exe: the old exe after a swap, and a download that did not finish
Type: files; Name: "{app}\dossier.exe.old"
Type: files; Name: "{app}\dossier.exe.new"
Type: files; Name: "{app}\dossier.exe.new.part"

[Code]
// Whether the installed Dossier knows `dossier --quit` (build 2026-11-20#08 and later). Its uninstall entry's DisplayVersion is
// "0.12 (build 2026-11-20#06)": the date and the number after "(build " are compared. No entry or no build: it is not asked.
function InstalledKnowsQuit: Boolean;
var
  V, Build, Day: String;
  P, N: Integer;
begin
  Result := False;
  if not RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{C61A77AD-D4A2-44EB-8CFB-B15A58A735F3}_is1', 'DisplayVersion', V) then
    exit;
  P := Pos('(build ', V);
  if P = 0 then
    exit;
  Build := Copy(V, P + 7, Length(V));
  P := Pos(')', Build);
  if P > 0 then
    Build := Copy(Build, 1, P - 1);
  Day := Copy(Build, 1, 10);
  N := StrToIntDef(Copy(Build, 12, Length(Build)), 0);
  Result := (CompareStr(Day, '2026-11-20') > 0) or ((Day = '2026-11-20') and (N >= 8));
  Log(Format('Installed Dossier %s knows --quit: %d', [V, Ord(Result)]));
end;

// Per user only (no "for all users" choice): the program stays where the user can write. So PATH is the user's own.
const
  PathKeyRoot = HKEY_CURRENT_USER;
  PathKeyName = 'Environment';

function PathHasApp(const Path, Dir: String): Boolean;
begin
  Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Path) + ';') > 0;
end;

procedure AddAppToPath;
var
  Path, Dir: String;
begin
  Dir := ExpandConstant('{app}');
  if not RegQueryStringValue(PathKeyRoot, PathKeyName, 'Path', Path) then
    Path := '';
  if PathHasApp(Path, Dir) then
    exit;
  // a PATH that ends with ';' keeps ending with one, so the uninstall (which takes ';<dir>' out) gives back the PATH as it was
  if Path = '' then
    Path := Dir
  else if Copy(Path, Length(Path), 1) = ';' then
    Path := Path + Dir + ';'
  else
    Path := Path + ';' + Dir;
  RegWriteExpandStringValue(PathKeyRoot, PathKeyName, 'Path', Path);
end;

procedure RemoveAppFromPath;
var
  Path, Dir: String;
  P: Integer;
begin
  Dir := ExpandConstant('{app}');
  if not RegQueryStringValue(PathKeyRoot, PathKeyName, 'Path', Path) then
    exit;
  Path := ';' + Path + ';';
  P := Pos(';' + Uppercase(Dir) + ';', Uppercase(Path));
  if P = 0 then
    exit;
  Delete(Path, P, Length(Dir) + 1);
  Path := Copy(Path, 2, Length(Path) - 2);
  RegWriteExpandStringValue(PathKeyRoot, PathKeyName, 'Path', Path);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('addtopath') then
    AddAppToPath;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RemoveAppFromPath;
end;

#include UpdateContract
