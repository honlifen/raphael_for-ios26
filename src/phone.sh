#!/usr/bin/env bash
set -euo pipefail
umask 077
if [[ -x /system/bin/tadb && ! -d /data/data/com.termux/files/usr/bin && $HOME == /root ]]; then
  adb(){ /system/bin/tadb "$@"; }
  base="$HOME/raphael-private"
else
  export PATH="/data/data/com.termux/files/usr/bin:$PATH"
  [[ $(getprop ro.product.device) == manet ]] || { echo '控制机不是 K70 Pro (manet)，停止'; exit 1; }
  base="$HOME/raphael-private"
fi
if [[ ${1:-} == fastboot ]]; then
  if ! command -v fastboot >/dev/null && [[ -x /system/bin/fastboot ]]; then
    fastboot(){ /system/bin/fastboot "$@"; }
  fi
  [[ $(fastboot devices | awk 'NF{n++} END{print n+0}') == 1 ]] || { echo '只连接一台 Fastboot 设备'; exit 1; }
  result=$(timeout 15 fastboot getvar product 2>&1)
  echo "$result"
  grep -Eq 'product: *raphael([[:space:]]|$)' <<<"$result"
  exit
fi
[[ ${1:-} == info || ${1:-} == backup ]] || { echo '使用 info / backup / fastboot'; exit 2; }
[[ $(adb devices | awk 'NR>1 && NF{n++} END{print n+0}') == 1 ]] || { echo '请只连接一台设备并授权 USB 调试'; exit 1; }
serial=$(adb -d get-serialno)
[[ -n $serial && $serial != unknown ]] || exit 1
device(){ adb -s "$serial" "$@"; }
[[ $(device shell getprop ro.product.device | tr -d '\r') == raphael ]] || { echo '设备代号不匹配，已停止'; exit 1; }
[[ $(device shell cat /sys/devices/soc0/soc_id | tr -d '\r') == 339 ]] || { echo '目标 SoC 不匹配'; exit 1; }
echo 'USB 目标机 raphael'
if [[ $1 == info ]]; then
  device shell 'for k in ro.product.device ro.product.model ro.board.platform ro.boot.hwc ro.build.fingerprint ro.boot.flash.locked ro.boot.slot_suffix; do echo "$k=$(getprop $k)"; done; grep MemTotal /proc/meminfo; grep -m1 Features /proc/cpuinfo; getevent -pl | grep "name:"; ls /dev/block/by-name'
  exit
fi
[[ $(device shell "su -c 'id -u'" | tr -d '\r') == 0 ]] || { echo 'ADB Shell 无法取得目标机 root，未开始备份'; exit 1; }
[[ ! -L $base ]] || exit 1
mkdir -p "$base"
chmod 700 "$base"
[[ $(stat -c %a "$base") == 700 ]] || exit 1
parts=(modemst1 modemst2 fsg fsc persist persistbak)
declare -A sizes
total=0
for part in "${parts[@]}"; do
  block=/dev/block/by-name/$part
  size=$(device shell "su -c 'blockdev --getsize64 $block'" | tr -d '\r')
  [[ $size =~ ^[0-9]+$ && $size -gt 0 && $size -le 536870912 ]] || { echo "无法确认 $part 大小"; exit 1; }
  sizes[$part]=$size
  total=$((total + size))
done
available=$(df -Pk "$base" | awk 'END {print $4}')
[[ $available =~ ^[0-9]+$ && $((available * 1024)) -ge $((total + 1048576)) ]] || { echo '私有目录空间不足'; exit 1; }
echo "预计读取 $total 字节"
cd "$(mktemp -d "$base/backup-XXXXXXXX")"
pwd
device shell getprop ro.build.fingerprint > build.txt
device shell 'ls -l /dev/block/by-name' > partitions.txt
for part in "${parts[@]}"; do
  block=/dev/block/by-name/$part
  size=${sizes[$part]}
  device shell -T "su -c 'cat $block'" > "$part.partial"
  [[ $(stat -c %s "$part.partial") == "$size" ]] || { echo "$part 长度不符"; exit 1; }
  digest=$(device shell "su -c 'sha256sum $block'" | awk '{print $1}')
  [[ $digest =~ ^[a-f0-9]{64}$ ]] || exit 1
  echo "$digest  $part.partial" | sha256sum -c -
  mv "$part.partial" "$part.img"
  echo "$digest  $part.img" >> SHA256SUMS.partial
done
sha256sum -c SHA256SUMS.partial
mv SHA256SUMS.partial SHA256SUMS
echo '仅所列分区校验完成，未备份个人数据。'
