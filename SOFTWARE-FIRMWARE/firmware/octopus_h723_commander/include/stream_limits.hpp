#pragma once
#include <array>
#include <cmath>
#include <cstdint>

namespace parol6 {
// Validate the sampled profile before enqueueing it. One position rounding
// error is at most half a step: first differences need one step of allowance,
// second differences need two. Limits apply in both directions.
struct StreamLimits {
  std::array<std::int32_t, 6> previous{};
  std::array<std::int64_t, 6> delta{};
  void reset(const std::array<std::int32_t, 6>& position) {
    previous = position;
    delta.fill(0);
  }
  bool accept(const std::array<std::int32_t, 6>& position, std::uint16_t period_us,
              const std::array<double, 6>& speed,
              const std::array<double, 6>& acceleration) {
    if (!period_us) return false;
    const double dt = period_us / 1000000.0;
    std::array<std::int64_t, 6> next{};
    for (unsigned i = 0; i < 6; ++i) {
      next[i] = static_cast<std::int64_t>(position[i]) - previous[i];
      if (std::abs(static_cast<double>(next[i])) > speed[i] * dt + 1.000001 ||
          std::abs(static_cast<double>(next[i] - delta[i])) >
              acceleration[i] * dt * dt + 2.000001) return false;
    }
    previous = position;
    delta = next;
    return true;
  }
};
}
