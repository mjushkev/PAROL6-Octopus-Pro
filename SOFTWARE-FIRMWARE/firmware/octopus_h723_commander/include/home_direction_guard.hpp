#pragma once

#include <cstddef>

namespace parol6 {
// AccelStepper can still be travelling toward a switch while braking for an
// away target. Check both target and actual pulse direction, not target alone.
constexpr bool home_direction_blocked(bool enabled, bool raw_active,
                                      bool stable_active, bool home_positive,
                                      long remaining_steps, float speed) {
  return enabled && (raw_active || stable_active) &&
      ((remaining_steps != 0 && (remaining_steps > 0) == home_positive) ||
       (speed != 0.0F && (speed > 0.0F) == home_positive));
}
}  // namespace parol6
