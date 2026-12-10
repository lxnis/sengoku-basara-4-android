// SPDX-License-Identifier: GPL-2.0-or-later
package com.gow3.android.game;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.function.Consumer;

/** bsr-android-quina: a personal build (bsr_android_apk.sh with BSR_PERSONAL=1) carries the player's own recomp
 *  module as assets/quina/bsr_recomp.so. It is installed once per APK into files/quina_b4s/bsr_recomp.so, where
 *  run-bionic.sh picks it up. A normal build has no such asset and this does nothing. Never publish a personal APK:
 *  the module is made from the game's code. */
final class QuinaRecomp {
    static void ensure(Context context, File files, Consumer<String> status) {
        InputStream asset;
        try { asset = context.getAssets().open("quina/bsr_recomp.so"); }
        catch (IOException none) { return; } // a normal build
        File dir = new File(files, "quina_b4s"), out = new File(dir, "bsr_recomp.so"), stamp = new File(dir, "apk.stamp");
        String apk;
        try {
            android.content.pm.PackageInfo info = context.getPackageManager().getPackageInfo(context.getPackageName(), 0);
            apk = info.lastUpdateTime + " " + info.versionName;
        } catch (Exception e) { apk = "unknown"; }
        try (InputStream in = asset) {
            if (out.isFile() && stamp.isFile() &&
                    apk.equals(new String(java.nio.file.Files.readAllBytes(stamp.toPath()), StandardCharsets.US_ASCII).trim()))
                return; // already installed from this APK
            status.accept("Installing the recomp module…");
            if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("Cannot create " + dir);
            File part = new File(dir, "bsr_recomp.so.part");
            try (FileOutputStream o = new FileOutputStream(part)) {
                byte[] buffer = new byte[1 << 20];
                int n;
                while ((n = in.read(buffer)) != -1) o.write(buffer, 0, n);
                o.getFD().sync();
            }
            if (!part.renameTo(out)) throw new IOException("Cannot install " + out);
            try (FileOutputStream o = new FileOutputStream(stamp)) { o.write(apk.getBytes(StandardCharsets.US_ASCII)); }
            android.util.Log.i("BSR", "recomp module installed: " + out + " (" + out.length() + " bytes)");
        } catch (Exception ex) {
            android.util.Log.e("BSR", "recomp module not installed, the game runs under FEX", ex);
        }
    }

    private QuinaRecomp() {}
}
