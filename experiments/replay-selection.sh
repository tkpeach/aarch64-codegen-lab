#!/usr/bin/env bash
# Run from the project root. Replays compilation and instruction selection pipelines.
set -eu

llc_bin="${LLC:-llc}"
mc_bin="${LLVM_MC:-llvm-mc}"
objdump_bin="${LLVM_OBJDUMP:-llvm-objdump}"

check_tool() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Error: Required tool '$1' not found in PATH. You can set LLC, LLVM_MC, or LLVM_OBJDUMP." >&2
    exit 1
  fi
}

run_day4() {
  echo "==> Replaying Day 4 (plus_4095, plus_4096, plus_4097)..."
  mkdir -p evidence/day4
  "$llc_bin" --version > evidence/day4/version.txt
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 \
    -global-isel=0 -fast-isel=0 -verify-machineinstrs -debug-pass=Structure \
    -print-after=aarch64-isel experiments/day4-add-imm.ll \
    -o evidence/day4/final.s 2> evidence/day4/selection.txt
  echo "    Output in evidence/day4/ (final.s, selection.txt)"
}

run_day5() {
  echo "==> Replaying Day 5 (8192, 8193, 16773120, 16777216)..."
  mkdir -p evidence/day5
  "$llc_bin" --version > evidence/day5/version.txt
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 \
    -global-isel=0 -fast-isel=0 -verify-machineinstrs -debug-pass=Structure \
    -print-after=aarch64-isel experiments/day5-add-imm.ll \
    -o evidence/day5/final.s 2> evidence/day5/selection.txt
  echo "    Output in evidence/day5/ (final.s, selection.txt)"
}

run_day6() {
  echo "==> Replaying Day 6 (product_sum, product_xor)..."
  mkdir -p evidence/day6
  "$llc_bin" --version > evidence/day6/version.txt
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 \
    -global-isel=0 -fast-isel=0 -verify-machineinstrs -debug-pass=Structure \
    -print-after=aarch64-isel experiments/day6-multiply.ll \
    -o evidence/day6/final.s 2> evidence/day6/selection.txt
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 \
    -global-isel=0 -fast-isel=0 -verify-machineinstrs \
    -filter-print-funcs=product_sum -print-after-all experiments/day6-multiply.ll \
    -o /dev/null 2> evidence/day6/stages.txt
  echo "    Output in evidence/day6/ (final.s, selection.txt, stages.txt)"
}

run_unit1() {
  echo "==> Replaying Unit 1 (SelectionDAG vs GlobalISel, shift directions, variable shift)..."
  mkdir -p evidence/unit1
  # GlobalISel stages for shift-direction
  for stage in irtranslator legalizer regbankselect instruction-select; do
    "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 -verify-machineinstrs \
      -global-isel -global-isel-abort=1 -stop-after="$stage" \
      experiments/shift-direction.ll -o "evidence/unit1/$stage.mir"
  done
  # SelectionDAG for shift-direction
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 -verify-machineinstrs \
    -global-isel=0 -fast-isel=0 -print-after=aarch64-isel \
    experiments/shift-direction.ll -o evidence/unit1/dag.s 2> evidence/unit1/isel.txt
  # Variable shift
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 -verify-machineinstrs \
    -global-isel=0 -fast-isel=0 -print-after=aarch64-isel \
    experiments/add-shift-variable.ll -o evidence/unit1/variable.s 2> evidence/unit1/variable-isel.txt
  echo "    Output in evidence/unit1/"
}

run_unit2() {
  echo "==> Replaying Unit 2 (ADD-immediate encodings and width comparisons)..."
  mkdir -p evidence/unit2
  run_day4
  run_day5
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 -verify-machineinstrs \
    -global-isel=0 -fast-isel=0 -print-after=aarch64-isel \
    experiments/imm-width.ll -o evidence/unit2/dag.s 2> evidence/unit2/isel.txt
  echo "    Output in evidence/unit2/ and evidence/day4/, evidence/day5/"
}

run_unit3() {
  echo "==> Replaying Unit 3 (Post-select optimizer & multiply consumer fusion)..."
  mkdir -p evidence/unit3
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 -verify-machineinstrs \
    -global-isel -global-isel-abort=1 \
    -print-before=aarch64-post-select-optimize -print-after=aarch64-post-select-optimize \
    experiments/add-shift-wide.ll -o evidence/unit3/wide.s 2> evidence/unit3/pair.txt
  run_day6
  echo "    Output in evidence/unit3/ (pair.txt, wide.s) and evidence/day6/"
}

run_unit4() {
  echo "==> Replaying Unit 4 (ARM64 basics: instructions, encoding, flags, call)..."
  check_tool "$mc_bin"
  check_tool "$objdump_bin"
  mkdir -p evidence/arm64-basics
  "$llc_bin" -mtriple=aarch64-unknown-linux-gnu -mcpu=generic -O2 \
    -global-isel=0 -fast-isel=0 -verify-machineinstrs -print-after=aarch64-isel \
    experiments/arm64-basics.ll -o evidence/arm64-basics/basics.s 2> evidence/arm64-basics/isel.txt
  "$mc_bin" -triple=aarch64-unknown-linux-gnu -filetype=obj \
    evidence/arm64-basics/basics.s -o evidence/arm64-basics/basics.o
  "$objdump_bin" -dr --disassembler-options=no-aliases \
    evidence/arm64-basics/basics.o > evidence/arm64-basics/encoding.txt
  echo "    Output in evidence/arm64-basics/ (basics.s, isel.txt, basics.o, encoding.txt)"
}

check_tool "$llc_bin"

case "${1:-all}" in
  4|day4) run_day4 ;;
  5|day5) run_day5 ;;
  6|day6) run_day6 ;;
  unit1|1|day1) run_unit1 ;;
  unit2|2|day2) run_unit2 ;;
  unit3|3|day3) run_unit3 ;;
  unit4|basics) run_unit4 ;;
  all)
    echo "Replaying all units..."
    run_unit4
    run_unit1
    run_unit2
    run_unit3
    echo "==> All experiments completed successfully!"
    ;;
  *)
    echo "Usage: bash experiments/replay-selection.sh {unit1|unit2|unit3|unit4|4|5|6|all}" >&2
    exit 2
    ;;
esac
