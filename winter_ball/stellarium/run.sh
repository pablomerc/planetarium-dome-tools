#!/bin/bash
R=$HOME/opt/stellarium/root
export LD_LIBRARY_PATH=$R/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export QT_PLUGIN_PATH=$R/usr/lib/x86_64-linux-gnu/qt5/plugins
export QT_QPA_PLATFORM_PLUGIN_PATH=$QT_PLUGIN_PATH/platforms
export QTWEBENGINEPROCESS_PATH=$R/usr/lib/x86_64-linux-gnu/qt5/libexec/QtWebEngineProcess
export QTWEBENGINE_DISABLE_SANDBOX=1
export STELLARIUM_DATA_ROOT=$R/usr/share/stellarium
exec $R/usr/bin/stellarium "$@"
