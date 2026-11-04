#include <AccelStepper.h>
#include "stream_limits.hpp"
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>
unsigned long test_clock=0;
namespace parol6::p6b1 {
struct Setpoint {std::array<std::int32_t,6> positions_steps{}; std::array<std::uint32_t,6> speeds_steps_s{};};
constexpr int limit=128;
}
std::array<AccelStepper,6> axes;
std::array<AccelStepper*,6> steppers{&axes[0],&axes[1],&axes[2],&axes[3],&axes[4],&axes[5]};
std::array<int,6> kPulsesPerDegree{114,356,161,36,36,89};
std::array<float,2> kServoMaximumPulseRate{5130,16020};
std::array<float,6> kCoordinatedMaximumDegreesPerSecond{45,45,45,45,45,45};
std::array<float,6> kCoordinatedMaximumAccelerationDegreesPerSecond2{120,120,120,120,120,120};
constexpr int kServoPulseWidthUs=8,kTmcPulseWidthUs=2;
std::uint16_t p6_period_us=10000;
int fault=0;
bool p6_validate_setpoint(const parol6::p6b1::Setpoint&){return true;}
bool p6_sensor_guards_safe(const parol6::p6b1::Setpoint&){return true;}
void p6_latch_fault(int f){fault=f;}
void enable_axis(std::size_t){}
std::int32_t p6_raw_steps(std::size_t i,std::int32_t n){return i==2?-n:n;}
std::int32_t p6_logical_steps(std::size_t i,std::int32_t n){return p6_raw_steps(i,n);}
bool home_is_logical_positive(std::size_t){return false;}
bool coordinated_home_sensor_guard_enabled(std::size_t){return false;}
bool home_sensor_asserted(std::size_t){return false;}
bool p6_stop_at_home_boundary(std::size_t){assert(false);return false;}
bool p6_apply_old(const parol6::p6b1::Setpoint& point) {
  if (!p6_validate_setpoint(point) || !p6_sensor_guards_safe(point)) {
    p6_latch_fault(parol6::p6b1::limit);
    return false;
  }
  for (std::size_t axis = 0U; axis < 6U; ++axis) {
    auto& stepper = *steppers[axis];
    const auto target = p6_raw_steps(axis, point.positions_steps[axis]);
    const auto delta = labs(target - stepper.currentPosition());
    if (delta == 0L) {
      // This sample can cancel a previous target that is still in flight.
      // Skipping it would keep driving toward the stale target after a reversal
      // or stationary waypoint. Do not enable an otherwise inactive axis.
      stepper.moveTo(target);
      continue;
    }
    const float hard_rate = axis < 2U
        ? kServoMaximumPulseRate[axis]
        : kCoordinatedMaximumDegreesPerSecond[axis] *
              static_cast<float>(kPulsesPerDegree[axis]);
    const float requested = static_cast<float>(point.speeds_steps_s[axis]);
    // A repeated endpoint has a zero timing-derived speed, but the axis may
    // still be catching up under its acceleration profile. Preserve the last
    // bounded tracking rate for that SAME target rather than forcing 1 step/s.
    // New targets (including reversals) must still apply their supplied rate.
    const bool settling_same_target = requested == 0.0F &&
        target == stepper.targetPosition();
    const float tracking_rate = settling_same_target
        ? stepper.maxSpeed() : fmaxf(1.0F, requested);
    stepper.setMaxSpeed(fminf(hard_rate, tracking_rate));
    stepper.setAcceleration(
        kCoordinatedMaximumAccelerationDegreesPerSecond2[axis] *
        static_cast<float>(kPulsesPerDegree[axis]));
    stepper.setMinPulseWidth(axis < 2U ? kServoPulseWidthUs : kTmcPulseWidthUs);
    enable_axis(axis);
    stepper.moveTo(target);
  }
  return true;
}

// PRODUCTION_FUNCTIONS
std::array<long,6> run(bool old) {
 test_clock=0;fault=0;
 for(auto& axis:axes){axis.setCurrentPosition(0);axis.setMaxSpeed(1);axis.setAcceleration(1);}
 const std::array<int,6> ends{1140,10680,4800,1800,-1800,5000};
 parol6::p6b1::Setpoint point;
 std::array<int,6> prior{},peak{};
 parol6::StreamLimits limits; limits.reset({});
 std::array<double,6> max_speed{}, max_accel{};
 for(int a=0;a<6;++a){max_speed[a]=45*kPulsesPerDegree[a];max_accel[a]=120*kPulsesPerDegree[a];}
 for(int sample=0;sample<=300;++sample){
  double t=sample/300.0;double s=t*t*t*(10+t*(-15+6*t));
  for(int a=0;a<6;++a){point.positions_steps[a]=std::lround(s*ends[a]);point.speeds_steps_s[a]=100*std::abs(point.positions_steps[a]-prior[a]);prior[a]=point.positions_steps[a];peak[a]=std::max(peak[a],int(point.speeds_steps_s[a]));}
  assert(limits.accept(point.positions_steps,10000,max_speed,max_accel));
  assert(old?p6_apply_old(point):p6_apply_setpoint(point));
  auto until=test_clock+10000;
  while(test_clock<until){for(auto& axis:axes){if(old)axis.run();else{axis.runSpeedToPosition();if(axis.distanceToGo()==0)axis.setSpeed(0);}}test_clock+=5;}
 }
 std::array<long,6> residual{};
 for(int a=0;a<6;++a)residual[a]=std::abs(p6_raw_steps(a,ends[a])-axes[a].currentPosition());
 std::cout<<(old?"old endpoint lag:":"new endpoint lag:");for(auto n:residual)std::cout<<" "<<n;std::cout<<"\n";
 // The old host now boosts every axis back to its peak after braking.
 if(old){for(int a=0;a<6;++a)point.speeds_steps_s[a]=peak[a];assert(p6_apply_old(point));}
 else {point.speeds_steps_s.fill(0);assert(p6_apply_setpoint(point));}
 return residual;
}
int main(){auto old=run(true);auto fixed=run(false);bool reproduced=false;for(int i=0;i<6;++i){reproduced |= old[i]>20;assert(fixed[i]<=2);}assert(reproduced);assert(!fault);
 parol6::StreamLimits limits;limits.reset({});
 std::array<double,6> speed{},accel{};speed.fill(1000);accel.fill(1000);
 std::array<std::int32_t,6> p{};p[0]=11;
 assert(!limits.accept(p,10000,speed,accel)); // abrupt acceleration
 p[0]=2;assert(limits.accept(p,10000,speed,accel));
 p[0]=4;assert(limits.accept(p,10000,speed,accel));
 p[0]=-20;assert(!limits.accept(p,10000,speed,accel)); // reversal/jump
 assert(limits.previous[0]==4); // rejected update cannot poison state
 assert(!limits.accept(p,0,speed,accel));
}
