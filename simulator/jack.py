"""Short, explicitly requested stereo probes on the Pi's known ALSA jack."""
import math
import struct
import subprocess


def samples(channel, volume):
    offset, hz = {"SPK_L": (0, 415), "SPK_R": (2, 523)}[channel]
    rate = 48000
    frames = rate * 3 // 4
    pcm = bytearray(frames * 4)
    for i in range(frames):
        fade = min(1.0, i / 1200, (frames - 1 - i) / 1200)
        amplitude = 32767 * volume * 0.001 * fade
        sample = int(amplitude * math.sin(math.tau * hz * i / rate))
        struct.pack_into("<h", pcm, 4 * i + offset, sample)
    return bytes(pcm)


def play(channel, volume):
    subprocess.run(["aplay", "-q", "-D", "hw:Headphones,0", "-t", "raw",
                    "-r", "48000", "-f", "S16_LE", "-c", "2"],
                   input=samples(channel, volume), timeout=3, check=True)
