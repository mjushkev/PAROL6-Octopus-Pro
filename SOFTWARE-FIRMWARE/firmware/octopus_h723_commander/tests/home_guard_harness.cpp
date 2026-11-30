// Native test doubles only. No GPIO or serial device can be opened here.
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <string>
#include "home_direction_guard.hpp"
#include "home_fault_context.hpp"

constexpr int LOW = 0;
constexpr std::size_t kJ5Axis = 4;
constexpr bool kJ6SensorHomeEnabled = false;
constexpr long kHomeInitialReleaseMilliDegrees = 30000;
constexpr long kHomeSeekMilliDegrees = 270000;
constexpr long kHomeBackoffMilliDegrees = 5000;
constexpr long kHomeMarginMilliDegrees = 500;
constexpr long kHomeLatchMilliDegrees = 3000;
constexpr long kJ5PostHomeStandbyMilliDegrees = -50000;
constexpr int kProfiles[] = {0};
constexpr float kHomeSpeedScale = 2.00F;
constexpr float kHomePrecisionSpeedScale = 1.20F;
constexpr int kHomePins[] = {0, 1, 2, 3, 4, 5};
enum class HomePhase {none, initial_backoff, fast_seek, latch_backoff,
                     backoff_margin, slow_seek, final_clear, post_home_standby};
enum class MotionKind {home};
struct Stepper {
  long position = 0, target = 0;
  float velocity = 0;
  int pulses = 0;
  long distanceToGo() { return target - position; }
  long currentPosition() { return position; }
  float speed() { return velocity; }
  void setCurrentPosition(long p) { position = target = p; velocity = 0; }
  void run() {
    if (position == target) return;
    position += velocity > 0 ? 1 : -1;
    ++pulses;
  }
};
std::array<Stepper, 6> axes;
std::array<Stepper*, 6> steppers{&axes[0], &axes[1], &axes[2], &axes[3], &axes[4], &axes[5]};
struct Input { bool stable = true; };
std::array<Input, 8> stop_states;
std::array<bool, 6> raw_high{true, true, true, true, true, true};
std::array<bool, 6> home_active_level{};
std::array<bool, 6> home_direction_positive{false, false, true, false, true, false};
std::array<bool, 6> homed{}, manual_home_temporary{};
bool p6_j1_auto_home = false, p6_binary_session = true;
int command_token = 0;
struct Motion {
  bool running = false, home_sensor_cleared = false;
  bool soft_limit_target = false;
  int hold_deadline_ms = 1000;
  std::size_t axis = 0;
  const int* profile = nullptr;
  HomePhase home_phase = HomePhase::none;
  MotionKind kind = MotionKind::home;
  std::array<bool, 2> initial_other_stops{true, true};
  int started_ms = 0;
} motion;
using MotionTask = Motion;
std::array<MotionTask, 6> p6_home_tasks{};
constexpr std::array<std::uint8_t, 2> p6_home_groups = {0x03U, 0x3CU};
std::size_t p6_home_index = 0;
std::array<bool, 6> home_configured{true, true, true, true, true, true};
bool watchdog_ready = true;
int failed_preflight_axis = -1;
bool preflight_axis(std::size_t axis) { return int(axis) != failed_preflight_axis; }
void service_home();
void service_motion() { service_home(); }
struct CoordinatedTask { std::array<bool, 6> moving{}; } coordinated;
struct QueueStub { int count = 4; void clear() { count = 0; } int size() { return count; } } p6_queue;
bool p6_motion_running = false, p6_finish_requested = false, p6_home_sequence_active = false;
bool motor_hold_active = false, coordinated_hold_active = false;
std::array<bool, 6> axis_enabled{};
struct JointBounds { long minimum_millidegrees, maximum_millidegrees; };
struct CalibrationBounds { std::array<JointBounds, 6> joints{{
  {-230000, 35000}, {0, 119536}, {0, 90329}, {0, 232694}, {-254250, 0}, {-180000, 180000}
}}; } calibration_record;
bool minimum_is_set(std::size_t) { return true; }
bool maximum_is_set(std::size_t) { return true; }
std::uint32_t p6_queue_empty_since_ms = 0, p6_faults = 0, p6_state = 0;
std::uint16_t p6_home_fault_context = 0;
namespace parol6::p6b1 {
constexpr std::uint32_t motors_enabled = 1U << 6, fault = 1U << 4, estop = 1U << 8;
constexpr std::uint32_t idle = 1, running = 2, homed = 4, limit = 8;
constexpr std::uint32_t boundary_stopped = 1U << 7;
}
struct SerialStub { template<typename T> void print(T) {} } Serial;
std::string result;
int digitalRead(int pin) { return raw_high[pin]; }
int millis() { return 0; }
void sample_sensors() {} // The test drives debounced and instantaneous levels separately.
void print_token(int) {}
void print_home_phase(std::size_t, const char*) {}
parol6::p6b1::HomeFailureReason p6_home_failure_reason(const char* result);
void p6_record_home_failure(std::size_t axis, HomePhase phase,
                            parol6::p6b1::HomeFailureReason reason);
float last_speed_scale = 0, last_acceleration_scale = 0;
void prepare_raw_move(std::size_t axis, long delta, int, float speed_scale = 1, float acceleration_scale = -1) {
  last_speed_scale = speed_scale;
  last_acceleration_scale = acceleration_scale;
  axis_enabled[axis] = true;
  auto& stepper = axes[axis];
  stepper.target = stepper.position + delta;
  stepper.velocity = delta > 0 ? 1 : -1;
}
void prepare_logical_move(std::size_t axis, long delta, int profile, float scale = 1, float acceleration_scale = -1) {
  prepare_raw_move(axis, axis == 2 ? -delta : delta, profile, scale, acceleration_scale);
}
void disable_axis(std::size_t axis) { axis_enabled[axis] = false; }
void disable_all() { axis_enabled.fill(false); }
long joint_position_millidegrees(std::size_t axis) { return axes[axis].position; }
bool apply_automatic_home_boundary(std::size_t) { return true; }
bool logical_target_is_safe(std::size_t, long) { return true; }
bool guarded_axis_sensor_changed(std::size_t) { return false; } // Unchanged pressed input.
bool p6_all_homed() { for (bool value : homed) if (!value) return false; return true; }
void p6_send_status() {}
bool position_is_near_home_boundary(std::size_t axis, long position) {
  return std::abs(position - (axis == 4 ? 0 : calibration_record.joints[axis].minimum_millidegrees)) <= 2000;
}
void end_motion(const char* why) {
  if (motion.kind == MotionKind::home && std::strcmp(why, "complete") != 0) {
    p6_record_home_failure(motion.axis, motion.home_phase,
                           p6_home_failure_reason(why));
  }
  result = why;
  motion.running = false;
}

// The test runner inserts these unmodified functions from production main.cpp:
// home_sensor_active, coordinated_home_sensor_guard_enabled,
// home_sensor_asserted, active_home_direction_blocked, start_home_phase,
// start_home, service_home. This is not a reimplementation of their logic.
// PRODUCTION_FUNCTIONS

int main() {
  motion.axis = 1;
  for (auto phase : {HomePhase::initial_backoff, HomePhase::fast_seek,
                     HomePhase::latch_backoff, HomePhase::post_home_standby}) {
    start_home_phase(phase);
    assert(std::abs(6.0F * last_speed_scale - 12.0F) < 0.0001F);
    assert(last_acceleration_scale == 1.0F);
  }
  for (auto phase : {HomePhase::slow_seek, HomePhase::final_clear}) {
    start_home_phase(phase);
    assert(std::abs(6.0F * last_speed_scale - 2.52F) < 0.0001F);
    assert(last_acceleration_scale == 0.35F);
  }
  start_home_phase(HomePhase::backoff_margin);
  assert(std::abs(6.0F * last_speed_scale - 3.6F) < 0.0001F);
  assert(last_acceleration_scale == 0.5F);
  for (std::size_t axis : {0U, 1U, 2U, 3U, 4U}) {
    p6_j1_auto_home = true;
    raw_high.fill(true);
    for (auto& input : stop_states) input.stable = true;
    raw_high[axis] = false; // Raw contact before debounce.
    axis_enabled.fill(true);
    const long boundary = axis == 4 ? 0 : calibration_record.joints[axis].minimum_millidegrees;
    for (bool expected_contact : {true, false}) {
      homed.fill(true);
      p6_faults = 0;
      p6_motion_running = true;
      p6_queue.count = 8;
      for (auto& a : axes) { a.position = 100; a.target = 200; a.velocity = 1; }
      axes[axis].position = expected_contact ? boundary : boundary + 10000;
      const auto positions_before = axes;
      assert(p6_stop_at_home_boundary(axis) == expected_contact);
      assert(p6_queue.count == 0 && !p6_motion_running);
      for (unsigned i = 0; i < 6; ++i) {
        assert(axes[i].position == positions_before[i].position);
        assert(axes[i].distanceToGo() == 0 && axes[i].speed() == 0);
        assert(axis_enabled[i]);
        assert(homed[i] == expected_contact);
      }
      if (expected_contact) {
        assert(!p6_faults && (p6_state & parol6::p6b1::boundary_stopped));
        const int away = home_direction_positive[axis] ? -1 : 1;
        axes[axis].target += away * 100;
        axes[axis].velocity = away;
        assert(!active_home_direction_blocked(axis));
      } else assert(p6_faults & parol6::p6b1::limit);
    }
  }
  p6_faults = 0;
  p6_j1_auto_home = false;
  const auto encoded_context = parol6::p6b1::encode_home_fault_context({
      2U, static_cast<std::uint8_t>(HomePhase::initial_backoff), 1U,
      parol6::p6b1::HomeFailureReason::active_start_not_released});
  const auto decoded_context =
      parol6::p6b1::decode_home_fault_context(encoded_context);
  assert(decoded_context.joint == 2U);
  assert(decoded_context.phase == static_cast<std::uint8_t>(HomePhase::initial_backoff));
  assert(decoded_context.stage == 1U);
  assert(decoded_context.reason ==
         parol6::p6b1::HomeFailureReason::active_start_not_released);

  // Run the production scheduler and per-axis state machine together.
  for (bool auto_j1 : {false, true}) {
    p6_faults = 0;
    p6_j1_auto_home = auto_j1;
    p6_home_index = 0;
    homed.fill(false);
    raw_high.fill(true);
    for (auto& input : stop_states) input.stable = true;
    p6_home_sequence_active = true;
    p6_start_next_home_axis();
    assert(p6_home_tasks[0].running == auto_j1);
    assert(p6_home_tasks[1].running);
    assert(!p6_home_tasks[2].running);
    auto before = axes;
    p6_service_home_sequence();
    assert(axes[1].pulses == before[1].pulses + 1);
    assert(axes[0].pulses == before[0].pulses + int(auto_j1));
    // J2 finishing alone must not start J3 while J1 is still homing.
    p6_home_tasks[1].running = false;
    homed[1] = true;
    if (auto_j1) {
      p6_service_home_sequence();
      assert(p6_home_index == 0 && !p6_home_tasks[2].running);
      p6_home_tasks[0].running = false;
      homed[0] = true;
    }
    p6_service_home_sequence();
    assert(p6_home_index == 1 && p6_home_tasks[2].running);
    assert(p6_home_tasks[3].running && p6_home_tasks[4].running);
    assert(!p6_home_tasks[5].running && homed[5] && manual_home_temporary[5]);
    before = axes;
    p6_service_home_sequence();
    assert(axes[2].pulses == before[2].pulses + 1);
    assert(axes[3].pulses == before[3].pulses + 1);
    assert(axes[4].pulses == before[4].pulses + 1);
    assert(axes[5].pulses == before[5].pulses);
    // J3 completes first; both wrist joints must continue independently.
    p6_home_tasks[2].running = false;
    homed[2] = true;
    p6_service_home_sequence();
    assert(p6_home_index == 1 && p6_home_tasks[3].running && p6_home_tasks[4].running);
    // J4 completes next; J5 must finish standby before the stage completes.
    p6_home_tasks[3].running = false;
    homed[3] = true;
    p6_service_home_sequence();
    assert(p6_home_sequence_active);
    p6_home_tasks[4].running = false;
    homed[4] = true;
    p6_service_home_sequence();
    assert(!p6_home_sequence_active && (p6_state & parol6::p6b1::homed));
  }
  // Failure on the first concurrent member must stop its peer before a pulse.
  p6_home_sequence_active = true;
  p6_home_index = 1;
  p6_start_next_home_axis();
  p6_home_tasks[3].home_phase = HomePhase::slow_seek;
  raw_high[3] = stop_states[3].stable = false;
  p6_service_home_sequence();
  assert(p6_home_tasks[3].home_phase == HomePhase::final_clear);
  assert(p6_home_tasks[4].home_phase == HomePhase::fast_seek);
  // Explicit stop clears every saved phase and holds all enabled axes.
  const auto enabled_before_stop = axis_enabled;
  p6_halt_preserving_hold();
  assert(axis_enabled == enabled_before_stop);
  for (const auto& task : p6_home_tasks) assert(!task.running);
  auto stopped = axes;
  p6_service_home_sequence();
  for (std::size_t axis = 0; axis < 6; ++axis)
    assert(axes[axis].pulses == stopped[axis].pulses);
  raw_high[3] = stop_states[3].stable = true;
  p6_home_sequence_active = true;
  p6_home_fault_context = 0;
  p6_start_next_home_axis();
  axes[2].position = axes[2].target; // J3 seek exhausted, no sensor edge
  int j4_pulses = axes[3].pulses;
  int peer_pulses = axes[4].pulses;
  p6_service_home_sequence();
  assert(p6_faults && !p6_home_sequence_active);
  auto failure_context =
      parol6::p6b1::decode_home_fault_context(p6_home_fault_context);
  assert(failure_context.joint == 3U);
  assert(failure_context.phase == static_cast<std::uint8_t>(HomePhase::fast_seek));
  assert(failure_context.stage == 2U);
  assert(failure_context.reason == parol6::p6b1::HomeFailureReason::sensor_not_found);
  assert(axes[3].pulses == j4_pulses);
  assert(axes[4].pulses == peer_pulses);
  for (const auto& task : p6_home_tasks) assert(!task.running);
  for (bool reference : homed) assert(!reference);
  for (const auto& stepper : axes) assert(stepper.position == stepper.target);
  // Failed group preflight schedules neither member.
  p6_faults = 0;
  p6_home_sequence_active = true;
  failed_preflight_axis = 4;
  p6_home_fault_context = 0;
  p6_start_next_home_axis();
  assert(p6_faults && !p6_home_sequence_active);
  failure_context = parol6::p6b1::decode_home_fault_context(p6_home_fault_context);
  assert(failure_context.joint == 5U);
  assert(failure_context.phase == static_cast<std::uint8_t>(HomePhase::none));
  assert(failure_context.stage == 2U);
  assert(failure_context.reason == parol6::p6b1::HomeFailureReason::preflight);
  for (const auto& task : p6_home_tasks) assert(!task.running);
  // Manual J6 zero still requires successful wrist driver setup before use.
  p6_faults = 0;
  p6_home_sequence_active = true;
  failed_preflight_axis = 5;
  p6_home_fault_context = 0;
  p6_start_next_home_axis();
  failure_context = parol6::p6b1::decode_home_fault_context(p6_home_fault_context);
  assert(p6_faults && !p6_home_sequence_active && !homed[5]);
  assert(failure_context.joint == 6U);
  assert(failure_context.reason == parol6::p6b1::HomeFailureReason::preflight);
  for (const auto& task : p6_home_tasks) assert(!task.running);
  failed_preflight_axis = -1;
  p6_j1_auto_home = false;
  const std::array<long, 6> expected_seek{270000, 124536, 95329, 237694, 259250, 270000};
  for (std::size_t axis = 0; axis < 6; ++axis)
    assert(home_seek_limit_millidegrees(axis) == expected_seek[axis]);

  // RC19 rollback restored the saved direction as homing authority.
  // Scheduling must honor it without emitting pulses during setup.
  p6_faults = 0;
  p6_home_sequence_active = true;
  p6_home_index = 0;
  p6_home_fault_context = 0;
  p6_j1_auto_home = false;
  homed.fill(false);
  home_direction_positive[1] = true;
  raw_high.fill(true);
  for (auto& input : stop_states) input.stable = true;
  const auto before_bad_calibration = axes;
  p6_start_next_home_axis();
  assert(!p6_faults && p6_home_sequence_active);
  assert(p6_home_tasks[1].running && axes[1].distanceToGo() > 0);
  assert(axes[1].pulses == before_bad_calibration[1].pulses);
  p6_halt_preserving_hold();

  // With the owner's J2 profile and its active-low switch already pressed,
  // the first commanded motion is a slow raw-positive retreat from home.
  p6_faults = 0;
  p6_home_sequence_active = true;
  p6_home_index = 0;
  p6_home_fault_context = 0;
  p6_state = 0;
  home_direction_positive[1] = false;
  home_active_level[1] = false;
  homed.fill(false);
  manual_home_temporary.fill(false);
  raw_high.fill(true);
  raw_high[1] = false;
  for (auto& input : stop_states) input.stable = true;
  stop_states[1].stable = false;
  axis_enabled.fill(false);
  for (auto& stepper : axes) stepper.setCurrentPosition(100);
  p6_start_next_home_axis();
  assert(p6_home_tasks[1].running);
  assert(p6_home_tasks[1].home_phase == HomePhase::initial_backoff);
  assert(axes[1].target > axes[1].position);
  const int j2_retreat_pulses = axes[1].pulses;
  p6_service_home_sequence();
  assert(axes[1].pulses == j2_retreat_pulses + 1);
  assert(axes[1].position > 100);
  p6_home_sequence_active = false;

  for (int invalid_case = 0; invalid_case < 8; ++invalid_case) {
    p6_faults = 0;
    p6_motion_running = p6_home_sequence_active = motion.running = false;
    coordinated.moving.fill(false);
    p6_queue.clear();
    homed.fill(true);
    axis_enabled.fill(true);
    for (auto& stepper : axes) stepper.setCurrentPosition(0);
    if (invalid_case == 1) p6_faults = 32;
    if (invalid_case == 2) p6_motion_running = true;
    if (invalid_case == 3) p6_home_sequence_active = true;
    if (invalid_case == 4) p6_queue.count = 1;
    if (invalid_case == 5) axes[2].velocity = 1;
    if (invalid_case == 6) axis_enabled[2] = false;
    if (invalid_case == 7) axes[1].target = 1;
    p6_halt_with_reference_check(true);
    for (bool reference : homed) assert(reference == (invalid_case == 0));
  }
  p6_faults = 0;
  homed.fill(true);
  p6_halt_with_reference_check(false); // Reconnect always invalidates.
  for (bool reference : homed) assert(!reference);
  // Exhaustive assertion/release/polarity/direction/velocity truth table.
  for (bool enabled : {false, true})
  for (bool raw : {false, true})
  for (bool stable : {false, true})
  for (bool home_positive : {false, true})
  for (long delta : {-10L, 0L, 10L})
  for (float velocity : {-2.0F, 0.0F, 2.0F}) {
    const long direction = home_positive ? 1 : -1;
    const bool expected = enabled && (raw || stable) &&
        (delta * direction > 0 || velocity * direction > 0);
    assert(parol6::home_direction_blocked(enabled, raw, stable, home_positive,
                                        delta, velocity) == expected);
  }
  for (std::size_t axis : {1U, 2U}) {
    auto& stepper = axes[axis];
    const int toward = home_direction_positive[axis] ? 1 : -1;
    raw_high[axis] = stop_states[axis].stable = false;
    homed[axis] = true;
    start_home(axis);
    assert(!homed[axis]);
    assert(motion.home_phase == HomePhase::initial_backoff);
    assert(stepper.distanceToGo() * toward < 0);
    int pulses = stepper.pulses;
    service_home();
    assert(stepper.pulses == pulses + 1); // Away is allowed on a pressed switch.
    raw_high[axis] = true;
    service_home();
    assert(motion.home_phase == HomePhase::initial_backoff); // Release needs debounce.
    stop_states[axis].stable = true;
    service_home();
    assert(motion.home_phase == HomePhase::fast_seek);
    assert(stepper.distanceToGo() * toward > 0);
    service_home();
    raw_high[axis] = false;
    pulses = stepper.pulses;
    service_home();
    assert(stepper.pulses == pulses); // Raw contact stops BEFORE debounce.
    assert(motion.home_phase == HomePhase::fast_seek);
    stop_states[axis].stable = false;
    service_home();
    assert(motion.home_phase == HomePhase::latch_backoff);
    assert(stepper.distanceToGo() * toward < 0);
    service_home();
    raw_high[axis] = stop_states[axis].stable = true;
    service_home();
    assert(motion.home_phase == HomePhase::backoff_margin);
    stepper.position = stepper.target;
    service_home();
    assert(motion.home_phase == HomePhase::slow_seek);
    assert(stepper.distanceToGo() * toward > 0);
    raw_high[axis] = false;
    pulses = stepper.pulses;
    service_home();
    assert(stepper.pulses == pulses);
    stop_states[axis].stable = false;
    service_home();
    assert(result == "complete" && homed[axis] && !motion.running);
    assert(stepper.position == 0);
    assert(axis_enabled[axis]); // Completing homing must not release gravity support.

    start_home(axis);
    stepper.position = stepper.target; // Stuck switch consumes 30-degree bound.
    service_home();
    assert(result == "sensor_stuck_active_30deg" && !homed[axis]);
    assert(!motion.running);

    // An assertion not yet debounced also selects initial release, not seek.
    stop_states[axis].stable = true;
    start_home(axis);
    assert(motion.home_phase == HomePhase::initial_backoff);

    raw_high[axis] = stop_states[axis].stable = false;
    homed[axis] = true;
    for (auto service : {service_jog, service_hold}) {
      for (int target_direction : {toward, -toward}) {
        // Even an away target must not emit residual toward braking pulses.
        stepper.target = stepper.position + target_direction * 100;
        stepper.velocity = static_cast<float>(toward);
        motion.running = true;
        pulses = stepper.pulses;
        service();
        assert(!motion.running && result == "limit_abort");
        assert(stepper.pulses == pulses);
      }
      prepare_raw_move(axis, -toward * 100, 0);
      motion.running = true;
      pulses = stepper.pulses;
      service();
      assert(motion.running && stepper.pulses == pulses + 1);
    }
  }
  for (std::uint32_t fault : {32U, 64U, 128U, 256U}) {
    const std::array<bool, 6> held{false, true, true, false, true, false};
    axis_enabled = held;
    homed.fill(true);
    p6_faults = 0;
    p6_queue.count = 8;
    p6_motion_running = p6_finish_requested = p6_home_sequence_active = true;
    motion.running = true;
    for (auto& stepper : axes) { stepper.target = stepper.position + 100; stepper.velocity = 10; }
    p6_latch_fault(fault);
    assert(p6_faults == fault && (p6_state & parol6::p6b1::fault));
    assert(!p6_motion_running && !p6_finish_requested && !p6_home_sequence_active);
    assert(!motion.running && p6_queue.count == 0);
    for (bool referenced : homed) assert(!referenced);
    for (auto& stepper : axes) assert(stepper.distanceToGo() == 0 && stepper.speed() == 0);
    if (fault == 256U) {
      for (bool enabled : axis_enabled) assert(!enabled); // Explicit power-release path retained.
    } else {
      assert(axis_enabled == held); // Never enable a previously disabled axis either.
      assert(p6_state & parol6::p6b1::motors_enabled);
      p6_latch_fault(fault);
      assert(axis_enabled == held); // Repeated fault processing is hold-preserving.
    }
  }
}
