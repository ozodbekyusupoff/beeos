#!/bin/bash
# sinov/iso.sh bios|uefi|ornatish <iso> — virtual kompyuterda yoqadi va suratga oladi
set -euo pipefail
M=$1 ISO=$2; mkdir -p surat; Q="qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 4096 -device virtio-vga,xres=1280,yres=800 -audiodev none,id=a -device intel-hda -device hda-duplex,audiodev=a -device qemu-xhci -device usb-tablet -nic user,model=virtio-net-pci -monitor unix:mon,server,nowait -display none -daemonize"
mon() { echo "$1" | socat - UNIX-CONNECT:mon >/dev/null; sleep "${2:-.3}"; }
shot() { mon "screendump $PWD/s.ppm" 1; convert s.ppm "surat/$M-$1.png"; echo "$M-$1: $(convert s.ppm -format '%[fx:mean] ranglar %k' info:)"; }
# BeeOS ekrani: qulf ekranida ham, ish stolida ham asal rangli piksellar ko‘p bo‘ladi
bee() { convert s.ppm -fuzz 18% -fill white -opaque '#8a6420' -fill white -opaque '#c98d1f' -fill black +opaque white -format '%[fx:mean*100]' info:; }
wait_bee() { for i in $(seq 1 "$1"); do sleep 5; mon "screendump $PWD/s.ppm" 1; b=$(bee); if (( $(echo "$b > 2" | bc) )); then echo "BeeOS ${i}x5 soniyada ko‘rindi ($b%)"; sleep 6; return; fi; done; shot kutildi; echo "BeeOS ko‘rinmadi ($b%)"; exit 1; }
tour() { shot 1-qulf; mon "sendkey ret" 3; shot 2-stol; mon "sendkey meta_l" 3; shot 3-uya; for c in k o m p; do mon "sendkey $c"; done; sleep 1; mon "sendkey ret" 4; shot 4-kompyuter; }
if [ $M = bios ]; then $Q -cdrom "$ISO" -boot d; shot 0-menyu; mon "sendkey ret"; wait_bee 40; tour
elif [ $M = uefi ]; then cp /usr/share/OVMF/OVMF_VARS_4M.ms.fd vars.fd
  $Q -machine q35,smm=on -global driver=cfi.pflash01,property=secure,value=on -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd -drive if=pflash,format=raw,file=vars.fd -drive if=none,id=u,format=raw,readonly=on,file="$ISO" -device usb-storage,drive=u,bootindex=1
  sleep 12; shot 0-menyu; mon "sendkey ret"; wait_bee 40; tour
else
  mkdir -p m; sudo mount -o loop,ro "$ISO" m; K=$(find m/install* -name vmlinuz | grep -v gtk | head -1); R=$(dirname "$K")/initrd.gz; echo "$K"; cp "$K" k; cp "$R" r; chmod u+w k r; sudo umount m
  if [ -n "${YANGI_JAVOB:-}" ]; then (cd linux && echo preseed.cfg | cpio -o -H newc | gzip) >> r; fi  # tayyor ISO’da yangi javoblarni sinash
  qemu-img create -q -f qcow2 d.qcow2 24G
  $Q -no-reboot -cdrom "$ISO" -drive file=d.qcow2,if=virtio -kernel k -initrd r -append "auto=true priority=critical locale=en_US.UTF-8 keymap=us partman-auto/disk=/dev/vda partman-auto/method=regular partman-partitioning/confirm_write_new_label=true partman/choose_partition=finish partman/confirm=true partman/confirm_nooverwrite=true grub-installer/bootdev=/dev/vda ---"
  same=0; for i in $(seq 1 90); do sleep 10; [ -S mon ] && pgrep -x qemu-system-x86 >/dev/null || { echo "o‘rnatish $((i*10)) soniyada tugadi"; break; }; (( i % 6 )) || { shot "o$i"; h=$(md5sum < s.ppm); [ "$h" = "${old:-}" ] && same=$((same+1)) || same=0; old=$h; [ $same -lt 4 ] || { echo "o‘rnatish bir ekranda to‘xtab qoldi"; exit 1; }; }; [ $i = 90 ] && { echo "o‘rnatish tugamadi"; exit 1; }; done
  # O‘rnatilgan disk ichi: yangilanish manbasi bor, root qulflangan
  sudo modprobe nbd max_part=8; sudo qemu-nbd -r -c /dev/nbd0 d.qcow2; sleep 2; sudo mount -o ro,noload /dev/nbd0p1 m; grep -c '^deb http' m/etc/apt/sources.list; sudo grep -q '^root:!' m/etc/shadow && echo "root qulflangan"; cat m/etc/hostname; sudo umount m; sudo qemu-nbd -d /dev/nbd0; sleep 1
  rm -f mon; $Q -drive file=d.qcow2,if=virtio; wait_bee 40; tour
fi
mon quit
