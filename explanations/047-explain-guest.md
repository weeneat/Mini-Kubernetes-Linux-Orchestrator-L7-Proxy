# 047 — Reproduce namespace verification in a disposable Linux guest

Suppose your Linux account cannot write `/proc/self/setgroups`. You
still want to know whether [the worker check](046-explain-namespace-worker.md)
would catch a broken supervisor on a kernel that allows mappings. Run
`python3 tools/namespace_vm.py "$KERNEL"` from the checkout with a trusted,
readable x86-64 Linux kernel. Follow the host first, then the guest.

## Build a temporary guest

Lines 1–7 import only standard library components. Lines 8–24 store a
script as a string. Python writes it to a file later. The shell commands
in that string run only inside the VM.

- Lines 25–29 guard the command entry point and make a private temporary
  directory. A 022 file mask makes files inside the guest readable to its
  test user. The outer directory remains private. Resolving the argument
  early catches a missing kernel. The archive sits outside its source tree
  so the archiver cannot recursively include its own output.
- Lines 30–35 prepare directories, a bootable `/init`, a link that lets
  BusyBox serve as the shell and a local hosts entry. Linux will execute
  `/init` as the first process. Setting its executable bit matters.
- Lines 36–39 locate the system interpreter's library under `/usr/lib`.
  `ldd` lists shared libraries required by that executable and its extension
  modules. The expression takes absolute paths followed by load addresses.
  The set removes duplicates. GNU `cp` copies dependencies under their
  original paths, following command-line symlinks and preserving symlinks
  inside the library tree. This targets Debian-style x86-64 systems.
- Lines 40–41 copy four named source files under `/work`. The guest
  receives no working tree mount, Git history, database or user home.
- Lines 42–44 collect NUL-delimited filenames and feed them to `cpio`.
  The `newc` archive records root ownership inside the guest. Creating
  those metadata records requires no host ownership change.
- Lines 45–48 start QEMU with two emulated CPUs, 512 MiB and a serial
  console. There is no guest disk or network adapter. Software emulation
  works without access to KVM. The parent captures output and enforces a
  120-second emulator timeout. An abnormal QEMU exit raises an exception.

## Boot, drop privileges and check the result

The guest shell at lines 8–13 mounts procfs and devtmpfs, enables loopback
and enters the copied project. Python starts in isolated mode with site
initialization disabled at lines 14–15. Lines 16–18 remove supplementary
groups, then switch group and user to 1000. Dropping the UID first could
remove permission to perform the group changes. Lines 19–21 print the
environment, then replace that interpreter with the unittest runner.
Project code first runs under the ordinary account.

Lines 22–23 print the test exit status before powering off the VM.
The host's lines 49–50 display the serial output and require one test,
an exact `OK` line and a successful guest status. A skipped test produces
a different summary. Leaving the context removes the temporary tree and
archive on success or an ordinary exception.

**Reasoning question.** A guest prints a failed assertion and powers off
normally. Which process owns the assertion's exit code, and what would
a caller miss by examining only the QEMU process?

## Revisit this version

This change follows `8bd1150`. Use `git log -1 --diff-filter=A -- explanations/047-explain-guest.md`.
The earlier numbered explanations cover unchanged code.
[Source, bytecode and performance](047-perf-guest.md)
