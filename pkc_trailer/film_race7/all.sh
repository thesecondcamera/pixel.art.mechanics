for r in "0 240" "240 480" "480 690" "690 897"; do node cap.cjs full $r > log_${r%% *}.txt 2>&1 & done; wait; echo done
