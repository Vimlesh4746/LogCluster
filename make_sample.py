"""Writes dataset/BGL.log: a synthetic sample in the real LogHub BGL line format.
Replace it with the real BGL.log from LogHub for the full dataset."""
import random
random.seed(7)
NORMAL = [
 "RAS KERNEL INFO instruction cache parity error corrected",
 "RAS KERNEL INFO {n} double-hummer alignment exceptions",
 "RAS KERNEL INFO CE sym {n}, at 0x{h}, mask 0x{h}",
 "RAS KERNEL INFO generating core.{n}",
 "RAS APP INFO ciod: Message code {n} is not 51 or 52",
 "RAS KERNEL INFO {n} total interrupts. 0 critical input interrupts",
 "RAS KERNEL INFO data TLB error interrupt",
 "RAS MMCS INFO idoproxydb hit ASSERT condition: ASSERT expression=0",
 "RAS DISCOVERY INFO Node card VPD check: missing U{n} node",
 "RAS KERNEL INFO program interrupt: illegal instruction",
]
FATAL = ["data storage interrupt on torus link", "uncorrectable memory error detected in DDR bank", "machine check interrupt: L3 ECC failure",
 "ciod: LOGIN chdir failed: permission denied", "kernel panic: unable to mount root filesystem", "link training failed, bad chip detected",
 "power module failure on midplane, shutting down", "fan speed critical, thermal shutdown initiated", "NFS stale file handle on I/O node mount",
 "tree network receiver parity error unrecoverable", "bglmaster: job killed due to node card failure", "service card temperature exceeded limit",
 "ido chip communication timeout with control system", "segmentation fault in application, core dumped", "PCI bus error on compute node",
 "ethernet link down on functional network", "DMA descriptor overflow detected", "boot sequence aborted: microloader checksum mismatch",
 "cache coherency violation in L2", "watchdog timer expired on compute chip", "firmware assertion failed in rts tree handler",
 "unexpected ciodb exit during job launch", "alignment trap with invalid address", "barrier network stuck, timeout waiting for nodes",
 "memory scrub found multiple uncorrectable errors", "rack power supply voltage out of range", "kernel stack overflow detected in interrupt handler"]
ALERT_LABELS = ["KERNDTLB","APPSEV","KERNMC","HARDWARE","KERNPOW","APPRES"]
rare_idx = set(random.sample(range(8000), len(FATAL)))
def node(): return f"R{random.randint(0,7):02d}-M{random.randint(0,1)}-N{random.randint(0,15)}-C:J{random.randint(2,17):02d}-U{random.randint(0,1)}1"
lines=[]
for i in range(8000):
    t = 1117838570 + i*7
    stamp = f"2005.06.{3+i//4000:02d} {node()} 2005-06-{3+i//4000:02d}-15.{random.randint(0,59):02d}.{random.randint(0,59):02d}.{random.randint(0,999999):06d} {node()}"
    if i in rare_idx:
        lab, msg = random.choice(ALERT_LABELS), "RAS KERNEL FATAL " + FATAL[sorted(rare_idx).index(i)]
    else:
        lab, msg = "-", random.choice(NORMAL)
    msg = msg.format(n=random.randint(1,9999), h=f"{random.randint(0,2**32):08x}")
    lines.append(f"{lab} {t} {stamp} {msg}")
open("dataset/BGL.log","w").write("\n".join(lines)+"\n")
print(len(lines),"lines written")
