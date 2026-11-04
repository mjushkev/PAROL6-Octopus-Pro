#pragma once
#include <cstdint>
#include <cmath>
#include <algorithm>
using boolean = bool;
using byte = unsigned char;
constexpr int HIGH=1, LOW=0, OUTPUT=1, INPUT=0;
extern unsigned long test_clock;
inline unsigned long micros(){return test_clock;}
inline void delayMicroseconds(unsigned int){}
inline void pinMode(unsigned char,int){}
inline void digitalWrite(unsigned char,int){}
inline void yield(){}
template<class T> T constrain(T x,T a,T b){return std::min(b,std::max(a,x));}
using std::max; using std::min;
