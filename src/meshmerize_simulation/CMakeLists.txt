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
install(PROGRAMS scripts/build_arena.py scripts/verify_simulation.py
  DESTINATION lib/${PROJECT_NAME})
install(FILES scripts/asset_paths.py DESTINATION lib/${PROJECT_NAME})

ament_package()
