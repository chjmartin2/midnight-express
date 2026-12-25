@echo off
setlocal
pushd "%~dp0"
set "exe=%ProgramFiles%\DOSBox Staging\dosbox.exe"
if not exist "%exe%" set "exe=dosbox.exe"
:video
cls
echo.
echo                 *   M I D N I G H T   E X P R E S S   *
echo.
echo                     VIDEO     1 of 2
echo.
echo                     1    CGA Composite (Old)
echo                     2    CGA Composite (New)
echo                     3    CGA 160x100 RGB
echo                     4    Tandy - 160x200
echo                     5    EGA/VGA - 320x200
echo                     6    Plantronics - EGA preview
echo                     7    CGA 160x100 RGB NO SNOW
echo.
echo                     Q    Quit
echo.
choice /n /c 1234567Q /m "                     Select video  "
set "v=%errorlevel%"
if %v% gtr 7 goto done
set "machine=cga"
set "era=new"
set "tv=off"
if %v% leq 2 set "tv=on"
if %v%==1 set "era=old"
if %v%==4 set "machine=tandy"
if %v%==5 set "machine=ega"
if %v%==6 (
  echo DOSBox Staging uses EGA for this preview. On ColorPlus hardware,
  echo run SLEIGH.COM in DOS and choose 6 for native two-plane output.
  set "machine=ega"
  set "v=5"
  pause
)
:sound
cls
echo.
echo                 *   M I D N I G H T   E X P R E S S   *
echo.
echo                     SOUND     2 of 2
echo.
echo                     1    PC Speaker
echo                     2    AdLib
echo                     3    Sound Blaster
echo                     4    MT-32 music + effects
echo                     5    Tandy PSG
echo.
echo                     Q    Back
echo.
echo             Center the stick or release the pad now.
echo             Any button starts.  1/3 fire.  2/4 pause.
echo             J re-centers.  K selects keyboard only.
echo.
choice /n /c 12345Q /m "                     Select sound  "
set "a=%errorlevel%"
if %a% gtr 5 goto video
set "psg=off"
if %a%==5 set "psg=psg"
set "midi=none"
set "mpu=none"
if %a%==4 (
  set "midi=mt32"
  set "mpu=uart"
)
"%exe%" --noprimaryconf --nolocalconf -conf SLEIGH.CONF -set "speaker tandy=%psg%" -set "dosbox machine=%machine%" -set "composite composite=%tv%" -set "composite era=%era%" -set "midi mpu401=%mpu%" -set "midi mididevice=%midi%" -set "mt32 romdir=%USERPROFILE%\AppData\Local\DOSBox\mt32-roms" -c "mount c ." -c "c:" -c "sleigh.com %v%%a%" -c "exit"
if errorlevel 1 pause
:done
popd
