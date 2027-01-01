// SPDX-License-Identifier: GPL-2.0-or-later
// KWin 6.8'deki shakecursor efektinin hızlandırılmış hali (Vlad Zahorodnii, KDE). Değişen yerler "Arristo" diye işaretli.
#include "shakecursor.h"

namespace KWin
{

KWIN_EFFECT_FACTORY_SUPPORTED(ShakeCursorEffect, "metadata.json", return ShakeCursorEffect::supported();)

} // namespace KWin

#include "main.moc"
