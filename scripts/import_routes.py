"""Rebuild the board with the Freerouting session (routing/desk-lamp-pcb.ses) merged in."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_pcb
import route

if __name__ == "__main__":
    tracks, vias = route.read_ses()
    print("SES: %d track segments, %d vias" % (len(tracks), len(vias)))
    gen_pcb.build(routes=(tracks, vias))
