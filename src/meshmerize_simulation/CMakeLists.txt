cmake_minimum_required(VERSION 3.8)
project(meshmerize_simulation)

find_package(ament_cmake REQUIRED)
find_package(gz_sim_vendor REQUIRED)
find_package(gz-sim8 REQUIRED)
add_library(meshmerize_finish_led SHARED src/finish_led.cpp)
target_compile_features(meshmerize_finish_led PRIVATE cxx_std_17)
target_link_libraries(meshmerize_finish_led PRIVATE gz-sim8::gz-sim8)
install(TARGETS meshmerize_finish_led LIBRARY DESTINATION lib)
install(DIRECTORY config models worlds DESTINATION share/${PROJECT_NAME})
# Blender helpers are development tools, not ROS nodes.
install(DIRECTORY scripts DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.py" PATTERN "__pycache__" EXCLUDE)
install(PROGRAMS scripts/build_arena.py scripts/verify_simulation.py scripts/verify_controller.py scripts/competition_referee.py scripts/verify_mission_gazebo.py scripts/render_validation.py scripts/analyze_match.py scripts/benchmark_controller.py scripts/generate_height_gauges.py scripts/render_prototype_layout.py
  DESTINATION lib/${PROJECT_NAME})
install(FILES scripts/asset_paths.py scripts/arena_oracle.py scripts/match_recording.py scripts/score_rules.py DESTINATION lib/${PROJECT_NAME})
if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(arena_oracle test/test_oracle.py)
  ament_add_pytest_test(match_recording test/test_match_recording.py)
  ament_add_pytest_test(tonight_tools test/test_tonight_tools.py)
endif()

ament_package()
