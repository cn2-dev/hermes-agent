# Custom NSIS macros for the OPEN-VERSE Windows installer.
#
# This build ships the application as an asar archive with the native/JS
# payload unpacked next to it:
#
#   resources/app.asar            <- package.json, dist/** except unpacked
#   resources/app.asar.unpacked/  <- **/*.node, **/prebuilds/**, dist/**
#
# The main entry point (dist/electron-main.mjs) lives INSIDE
# app.asar.unpacked, so that directory is load-bearing: deleting it makes the
# app die on launch with "ENOENT ... app.asar.unpacked/dist/electron-main.mjs".
# It must never be removed after this installer has written it.
#
# Electron resolves the application directory in this order:
#
#   resources/app.asar  ->  resources/app  ->  resources/default_app.asar
#
# and the first entry that exists wins. A build that installs the application
# UNPACKED (asar off, app in resources/app) can be shadowed by leftovers of an
# archive build: on a machine where the old installer never wrote an uninstall
# registry entry electron-builder has nothing to uninstall during the upgrade,
# so a stale app.asar survives - and it then silently shadows the freshly
# installed resources/app folder. The visible result is a crash on launch: the
# stale archive still carries the old package.json with "type": "module", so
# the CommonJS main process dies with "require is not defined in ES module
# scope" before the window is ever created.
#
# customInstall therefore only cleans up when THIS build really installed the
# unpacked resources/app folder (resources/app/package.json exists). That
# condition can never be true for the current archive-based build, so both
# cleanup branches are inert here and the freshly extracted payload survives.

!macro customInstall
  # The unpacked payload of this build has to be there - otherwise this
  # installer did not write an app folder, and an archive that is still there
  # belongs to a build that ships one on purpose.
  IfFileExists "$INSTDIR\resources\app\package.json" 0 openVerseStaleArchiveDone

  ClearErrors
  IfFileExists "$INSTDIR\resources\app.asar" 0 openVerseStaleSidecarDone
  Delete "$INSTDIR\resources\app.asar"

  # The error flag has to be read right here. A later command that succeeds
  # would clear it again and hide the failure.
  IfErrors 0 openVerseStaleSidecarDone

  # The archive is still open, which means an older OPEN-VERSE is running.
  # Leaving it in place would boot the old main process, so say so instead of
  # failing silently.
  DetailPrint "OPEN-VERSE: could not remove the app.asar of the previous version."
  IfSilent openVerseStaleSidecarDone
  MessageBox MB_OK|MB_ICONEXCLAMATION "OPEN-VERSE could not remove the app.asar of the previously installed version because it is still in use. Close OPEN-VERSE and run this installer again."
  openVerseStaleSidecarDone:

  # An archive that was shipped together with unpacked files leaves this
  # directory behind as well. It is harmless on its own, but it is dead weight
  # from a version that is no longer installed. Only reachable when this build
  # installed resources/app - an archive build keeps its own sidecar.
  ClearErrors
  IfFileExists "$INSTDIR\resources\app.asar.unpacked" 0 openVerseStaleArchiveDone
  RMDir /r "$INSTDIR\resources\app.asar.unpacked"
  openVerseStaleArchiveDone:
!macroend
