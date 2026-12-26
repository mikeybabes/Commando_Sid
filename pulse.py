"""Approximate the Python player's pulse weights in YM total-level units."""
from math import log10, pi, sin

def pulse(width,bass):
    def level(n):
        gain=abs(sin(pi*n*width/4096))/n
        if bass and n==1:
            gain=.18+.85*gain
        gain*=1.21*n**.26 if bass else n**.10
        return max(0,min(64,round(-20*log10(max(.001,gain))/.75)))
    return bytes(level(n) for n in (1,5,3,7,2,6,4,9))

def tables():
    return b''.join(pulse(2080+224*i,False) for i in range(8))+b''.join(
        pulse(258+34*i,True) for i in range(8))
