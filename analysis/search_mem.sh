#!/system/bin/sh
PID=$1
while read -r START PAGES LABEL; do
  OUT=$(dd if=/proc/$PID/mem bs=4096 skip=$START count=$PAGES 2>/dev/null | grep -aob -e 'Menu_HeroLotteryMain_UGUI.lua.bytes' -e 'OnClickRewardBtn' -e 'milestoneInfo' -e 'Module/HeroLottery' | head -20)
  if [ -n "$OUT" ]; then
    echo "HIT START=$START PAGES=$PAGES LABEL=$LABEL"
    echo "$OUT"
  fi
done < /data/local/tmp/regions.txt
echo SEARCH_DONE
