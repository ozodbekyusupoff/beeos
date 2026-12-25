#!/bin/bash
# BeeOS ISO. debian:trixie ichida, root bilan: linux/yig.sh <beeos-live.tar.gz> <chiqish papkasi>
set -euo pipefail
S=$(cd "$(dirname "$0")" && pwd); LIVE=$(realpath "$1"); OUT=$(realpath "$2")
export DEBIAN_FRONTEND=noninteractive
apt-get update -q; apt-get install -yq --no-install-recommends live-build ca-certificates librsvg2-bin python3 xz-utils zstd
mkdir -p /yig && cd /yig
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main non-free-firmware" \
  --mirror-bootstrap http://deb.debian.org/debian/ --mirror-binary http://deb.debian.org/debian/ --mirror-chroot-security http://security.debian.org/debian-security/ --mirror-binary-security http://security.debian.org/debian-security/ \
  --debian-installer live --debian-installer-distribution trixie --debian-installer-gui true --firmware-chroot false --memtest none --apt-recommends false --uefi-secure-boot enable \
  --chroot-squashfs-compression-type zstd --bootappend-live "boot=live nocomponents quiet splash" --iso-application BeeOS --iso-publisher "Ozodbek Sobirjonovich" --iso-volume "BEEOS" --image-name beeos
cat > config/package-lists/bee.list.chroot <<'L'
live-boot live-config live-config-systemd systemd-sysv dbus-user-session libpam-systemd polkitd rtkit systemd-timesyncd ca-certificates curl python3
labwc greetd chromium libgl1-mesa-dri mesa-vulkan-drivers fonts-inter fonts-noto-core fonts-noto-color-emoji xkb-data
network-manager wpasupplicant wireless-regdb bluez pipewire pipewire-pulse pipewire-alsa wireplumber libspa-0.2-bluetooth alsa-ucm-conf udisks2 dosfstools exfatprogs ntfs-3g brightnessctl
plymouth unattended-upgrades zstd
firmware-linux-free firmware-misc-nonfree firmware-amd-graphics firmware-intel-graphics firmware-intel-sound firmware-sof-signed firmware-iwlwifi firmware-realtek firmware-atheros firmware-brcm80211 firmware-mediatek intel-microcode amd64-microcode
L
I=config/includes.chroot
mkdir -p $I/usr/share/beeos $I/usr/lib/beeos $I/etc/{greetd,xdg/beeos,chromium/policies/managed,default/grub.d,apt/apt.conf.d,fonts/conf.d} $I/usr/share/plymouth/themes/bee config/includes.installer config/hooks/normal
tar xzf "$LIVE" -C $I/usr/share/beeos; test -f $I/usr/share/beeos/live/index.html
install -m755 "$S/beeosd.py" $I/usr/lib/beeos/beeosd.py
cat > $I/usr/lib/beeos/start <<'L'
#!/bin/sh
export XKB_DEFAULT_LAYOUT=us,ru,uz XKB_DEFAULT_OPTIONS=grp:alt_shift_toggle WLR_RENDERER_ALLOW_SOFTWARE=1 XDG_CURRENT_DESKTOP=labwc XDG_SESSION_TYPE=wayland LANG=C.UTF-8
exec labwc -C /etc/xdg/beeos -s /usr/lib/beeos/session
L
cat > $I/usr/lib/beeos/session <<'L'
#!/bin/sh
(while :; do /usr/lib/beeos/beeosd.py; sleep 1; done) &
until curl -so /dev/null http://127.0.0.1:4711/live/index.html; do sleep .1; done
while :; do
  chromium --user-data-dir="$HOME/.beeos" --ozone-platform=wayland --kiosk --no-first-run --no-default-browser-check --disable-session-crashed-bubble --hide-crash-restore-bubble --password-store=basic --autoplay-policy=no-user-gesture-required http://127.0.0.1:4711/live/index.html
  sleep 1
done
L
chmod 755 $I/usr/lib/beeos/{start,session}
cat > $I/etc/greetd/config.toml <<'L'
[terminal]
vt = 7
[initial_session]
command = "/usr/lib/beeos/start"
user = "bee"
[default_session]
command = "/usr/lib/beeos/start"
user = "bee"
L
cat > $I/etc/xdg/beeos/rc.xml <<'L'
<?xml version="1.0"?>
<labwc_config>
  <core><decoration>server</decoration><gap>0</gap></core>
  <keyboard><keybind key="A-F10"><action name="NextWindow"/></keybind></keyboard>
</labwc_config>
L
echo '{"MetricsReportingEnabled":false,"DefaultBrowserSettingEnabled":false,"PasswordManagerEnabled":false,"AutofillCreditCardEnabled":false,"TranslateEnabled":false,"DeveloperToolsAvailability":2,"DownloadDirectory":"/home/bee/Fayllar","PromptForDownloadLocation":false,"BackgroundModeEnabled":false}' > $I/etc/chromium/policies/managed/bee.json
# GRUB_DISTRIBUTOR o‘zgartirilmaydi: imzolangan GRUB faqat EFI/debian papkasini o‘qiydi.
printf 'GRUB_TIMEOUT=0\nGRUB_TIMEOUT_STYLE=hidden\nGRUB_CMDLINE_LINUX_DEFAULT="quiet splash"\n' > $I/etc/default/grub.d/bee.cfg
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > $I/etc/apt/apt.conf.d/20auto-upgrades
echo '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><alias><family>system-ui</family><prefer><family>Inter</family><family>Noto Sans</family></prefer></alias></fontconfig>' > $I/etc/fonts/conf.d/45-bee.conf
T=$I/usr/share/plymouth/themes/bee
rsvg-convert -w 180 -h 180 "$S/logo.svg" -o $T/logo.png
printf '[Plymouth Theme]\nName=BeeOS\nDescription=BeeOS\nModuleName=script\n[script]\nImageDir=/usr/share/plymouth/themes/bee\nScriptFile=/usr/share/plymouth/themes/bee/bee.script\n' > $T/bee.plymouth
cat > $T/bee.script <<'L'
Window.SetBackgroundTopColor(0.055, 0.059, 0.071); Window.SetBackgroundBottomColor(0.055, 0.059, 0.071);
logo.image = Image("logo.png"); logo.sprite = Sprite(logo.image);
logo.sprite.SetX(Window.GetWidth() / 2 - logo.image.GetWidth() / 2); logo.sprite.SetY(Window.GetHeight() / 2 - logo.image.GetHeight() / 2);
t = 0; fun refresh() { t++; logo.sprite.SetOpacity(0.7 + 0.3 * Math.Sin(t / 18)); } Plymouth.SetRefreshFunction(refresh);
L
cat > config/hooks/normal/9000-bee.hook.chroot <<'L'
#!/bin/sh
set -e
useradd -m -u 1000 -s /usr/sbin/nologin bee; passwd -l bee; passwd -l root
for g in audio video input render netdev plugdev bluetooth; do getent group $g >/dev/null && adduser --quiet bee $g; done
install -d -o bee -g bee /home/bee/Fayllar
echo beeos > /etc/hostname; printf '127.0.0.1 localhost\n127.0.1.1 beeos\n' > /etc/hosts
ln -sf /usr/share/zoneinfo/Asia/Tashkent /etc/localtime; echo Asia/Tashkent > /etc/timezone
rm -f /etc/os-release; sed -e 's/^PRETTY_NAME=.*/PRETTY_NAME="BeeOS 1.0"/' -e 's/^NAME=.*/NAME="BeeOS"/' /usr/lib/os-release > /etc/os-release
systemctl enable greetd NetworkManager bluetooth; systemctl set-default graphical.target; systemctl mask getty@tty1.service
plymouth-set-default-theme bee; update-initramfs -u
L
# O‘rnatuvchi: parol va tarmoq so‘ramaydi, diskni esa foydalanuvchi o‘zi tanlaydi va tasdiqlaydi.
cat > config/includes.installer/preseed.cfg <<'L'
d-i netcfg/enable boolean false
d-i netcfg/get_hostname string beeos
d-i netcfg/get_domain string
d-i passwd/root-login boolean true
d-i passwd/root-password-crypted password !
d-i passwd/make-user boolean false
d-i clock-setup/utc boolean true
d-i clock-setup/ntp boolean false
d-i time/zone string Asia/Tashkent
d-i apt-setup/use_mirror boolean false
d-i apt-setup/cdrom/set-first boolean false
d-i apt-setup/services-select multiselect
d-i pkgsel/run_tasksel boolean false
d-i pkgsel/upgrade select none
popularity-contest popularity-contest/participate boolean false
d-i grub-installer/only_debian boolean true
d-i partman-auto/choose_recipe select atomic
d-i finish-install/reboot_in_progress note
d-i preseed/late_command string printf 'deb http://deb.debian.org/debian trixie main non-free-firmware\ndeb http://deb.debian.org/debian trixie-updates main non-free-firmware\ndeb http://security.debian.org/debian-security trixie-security main non-free-firmware\n' > /target/etc/apt/sources.list; printf 'beeos\n' > /target/etc/hostname; in-target plymouth-set-default-theme bee; in-target update-initramfs -u; in-target update-grub
L
rsvg-convert -w 200 -h 200 "$S/logo.svg" -o /tmp/l.png
cat > /tmp/s.svg <<L
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="800" height="600"><rect width="800" height="600" fill="#0e0f12"/><image x="350" y="60" width="100" height="100" xlink:href="data:image/png;base64,$(base64 -w0 /tmp/l.png)"/></svg>
L
rsvg-convert -w 800 -h 600 /tmp/s.svg -o config/splash.png
cat > config/hooks/normal/9100-bee.hook.binary <<'L'
#!/bin/sh
set -e
for f in $(find boot/grub isolinux -name '*.cfg' 2>/dev/null); do
  sed -i -e 's/Live system ([^)]*fail-safe[^)]*)/BeeOS (xavfsiz rejim)/' -e 's/Live system ([^)]*)/BeeOS (diskka tegmasdan)/' -e 's/Live system/BeeOS/' -e 's/Start installer with speech synthesis/Install with speech/' -e 's/Graphical installer\|Start installer\|Graphical install$/BeeOS: diskka ornatish/' -e 's/Debian GNU\/Linux/BeeOS/g' "$f"
done
for p in boot/grub/splash.png isolinux/splash.png; do [ -f $p ] && cp ../config/splash.png $p || true; done
find boot/grub isolinux -name '*.cfg' -exec grep -H 'menuentry\|menu label\|timeout' {} + || true
L
chmod +x config/hooks/normal/*bee*
lb build 2>&1 | tee "$OUT/yigish.log" | grep -E "^P: |^E: |^W: |rror" || true
f=$(ls beeos*.iso); mv "$f" "$OUT/BeeOS-1.0-amd64.iso"; cd "$OUT"; ls -l; [ $(stat -c %s BeeOS-1.0-amd64.iso) -lt 2147483648 ] || { echo "ISO 2 GB dan katta, GitHub qabul qilmaydi"; exit 1; }
