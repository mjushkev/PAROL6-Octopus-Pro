#pragma once

#include <cstdint>

namespace parol6::p6b1 {

// Encoded in the final 16-bit word of the fixed-size STATUS payload.
// joint is one-based (0 means no homing failure); phase matches HomePhase;
// stage is one-based (0 means no stage); reason is a HomeFailureReason value.
enum class HomeFailureReason : std::uint8_t {
  none = 0U,
  preflight = 1U,
  active_start_not_released = 2U,
  sensor_not_found = 3U,
  sensor_failed_to_clear = 4U,
  latch_not_found = 5U,
  j4_clear_failed = 6U,
  j5_standby_failed = 7U,
  host_timeout = 8U,
  auxiliary_stop = 9U,
  unexpected_end = 10U,
  owner_configuration_mismatch = 11U,
};

struct HomeFaultContext {
  std::uint8_t joint = 0U;
  std::uint8_t phase = 0U;
  std::uint8_t stage = 0U;
  HomeFailureReason reason = HomeFailureReason::none;
};

constexpr std::uint16_t encode_home_fault_context(
    HomeFaultContext context) noexcept {
  return static_cast<std::uint16_t>(context.joint & 0x07U) |
         static_cast<std::uint16_t>((context.phase & 0x07U) << 3U) |
         static_cast<std::uint16_t>((context.stage & 0x03U) << 6U) |
         static_cast<std::uint16_t>(
             static_cast<std::uint8_t>(context.reason) << 8U);
}

constexpr HomeFaultContext decode_home_fault_context(
    std::uint16_t encoded) noexcept {
  return HomeFaultContext{
      static_cast<std::uint8_t>(encoded & 0x07U),
      static_cast<std::uint8_t>((encoded >> 3U) & 0x07U),
      static_cast<std::uint8_t>((encoded >> 6U) & 0x03U),
      static_cast<HomeFailureReason>((encoded >> 8U) & 0xFFU),
  };
}

}  // namespace parol6::p6b1
