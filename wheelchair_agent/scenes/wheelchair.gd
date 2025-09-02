extends VehicleBody3D
class_name Wheelchair 

# Wheelchair physics settings
var left_wheel_force = 0.0
var right_wheel_force = 0.0
var max_force = 20.0
var turn_speed_modifier = 5  # How much turning affects wheel speed

# Get references to the rear wheels and AI controller
@onready var rear_left_wheel = $rear_left
@onready var rear_right_wheel = $rear_right
@onready var initial_transform := transform
@onready var ai_controller = $AIController3D

# Target reference for reward calculation
@onready var target = get_node("../Target")

# Episode management
var current_step = 0
var initial_distance_to_target = 0.0
var last_distance_to_target = 0.0
var max_episode_steps = 10000
var stuck_counter = 0
var last_position_2d = Vector2.ZERO
var stuck_threshold = 1000

# Store current action from AI
var current_action = [0.0, 0.0]

# Variables for Movement Quality Tracking
var movement_data = {
	"positions": [],
	"times": [],
	"speeds": [],
	"smooth_score": 0.0,
	"total_distance": 0.0,
	"episode_time": 0.0
}

var last_position = Vector3.ZERO
var last_speed = 0.0
var data_collection_interval = 0.1  # Collect data every 0.1 seconds
var data_timer = 0.0

# Spatial tracking variables
var grid_size = 1.0  # 1 meter grid squares
var area_bounds = {"min_x": -20, "max_x": 20, "min_z": -20, "max_z": 20}
var accessibility_grid = {}  # Dictionary to store grid data
var current_grid_pos = Vector2i.ZERO

var current_episode_metrics = {
	"target_reached": false,
	"time_to_target": 0.0,
	"episode_fluidity_score": 0.0,
	"episode_efficiency_score": 0.0,
	"episode_completion_score": 0.0,
	"overall_score": 0.0
}

# Tracking variables for metrics
var total_episodes = 0
var successful_episodes = 0
var target_reach_times = []
var episode_start_time = 0.0
var reached_target = false

# Multi-position training configuration
var start_positions = [
	Vector3(0, 1.1, 0),        # Position 0: Entrance (original)
	Vector3(5.6, 1.1, -10.6),     # Position 1: Living room
	Vector3(-2.8, 1.1, -7.8),      # Position 2 : Bedroom
	Vector3(-3.05, 1.1, 10.99)     # Position 3 : Middle of the bathroom
]

var target_positions = [
	Vector3(-4.65, 0.1, 2.9),  # Target 0: Original chest location
	Vector3(-4.893, 0.1, 11.633),       # Target 1: Toilet target
	Vector3(-1.5, 0.1, 7.3),          # Target 2: Shower
	Vector3(-9.3, 0.1, 0.87)       # Target 3 : Kitchen entrance
	#Vector3(-1.5, 0.1, 13.158)
]

# Position tracking
var current_start_id = 0
var current_target_id = 0
var use_position_randomization = true 
var episode_path_data = []  # Store position data for current episode
var path_collection_interval = 0.2  # Collect path data every 0.2 seconds
var path_timer = 0.0

func _ready():
	# Lower center of mass for stability
	center_of_mass = Vector3(0, -0.2, 0)
	mass = 80.0  # Realistic wheelchair + person weight
	angular_damp = 1.5
	linear_damp = 0.8
	
	# Disable steering on wheels - we'll handle rotation through differential speed
	if rear_left_wheel:
		rear_left_wheel.use_as_steering = false
	if rear_right_wheel:
		rear_right_wheel.use_as_steering = false
	
	# Store initial distance to target for reward calculation
	if target:
		initial_distance_to_target = global_position.distance_to(target.global_position)
		last_distance_to_target = initial_distance_to_target
	last_position = global_position
	last_position_2d = Vector2(global_position.x, global_position.z)
	initialize_accessibility_grid()
	initialize_accessibility_tracking()
	initialize_accessibility_tracking()
	randomize_positions()

func _physics_process(delta):
	current_step += 1
	check_episode_termination()
	
	# Get input - either from keyboard or AI controller
	var forward_input = 0.0
	var turn_input = 0.0
	
	# Check if AI controller exists and is in model mode
	if ai_controller and ai_controller.heuristic == "model":
		# Use the action set by the AI controller
		forward_input = current_action[0]
		turn_input = current_action[1]
	else:
		# Manual control for testing
		if Input.is_action_pressed("ui_up"):
			forward_input = 1.0
		elif Input.is_action_pressed("ui_down"):
			forward_input = -1.0
		
		if Input.is_action_pressed("ui_right"):
			turn_input = -1.0
		elif Input.is_action_pressed("ui_left"):
			turn_input = 1.0
	
	# Apply the movement
	apply_movement(forward_input, turn_input)
	collect_movement_data(delta)

func check_episode_termination():
	# Terminate if max steps reached
	if current_step >= max_episode_steps:
		game_over(0)  # No reward for timeout
		return
	
	# Check if wheelchair is stuck (not moving from position)
	var current_pos = Vector2(global_position.x, global_position.z)
	var distance_moved = current_pos.distance_to(last_position_2d)
	
	if distance_moved < 0.25:  # Less than 0.1 units moved
		stuck_counter += 1
		if stuck_counter >= stuck_threshold:
			game_over(-10)  # Penalty for getting stuck
			return
	else:
		stuck_counter = 0
		# Update last position only when we've moved significantly
		last_position_2d = current_pos
	
	# Check if wheelchair fell off the platform or went too far
	var pos = global_position
	if pos.y < -5 or abs(pos.x) > 30 or abs(pos.z) > 30:
		#print("gameover -20")
		game_over(-20)  # Penalty for going out of bounds
		return

func apply_movement(forward_input: float, turn_input: float):
	# Calculate individual wheel forces
	var left_wheel_speed = forward_input
	var right_wheel_speed = forward_input
	
	# Apply turning: opposite wheel directions for stationary turning
	if abs(turn_input) > 0.1:
		if abs(forward_input) < 0.1:  # Stationary turning
			left_wheel_speed = -turn_input * turn_speed_modifier
			right_wheel_speed = turn_input * turn_speed_modifier
		else:  # Turning while moving
			left_wheel_speed = forward_input - (turn_input * turn_speed_modifier)
			right_wheel_speed = forward_input + (turn_input * turn_speed_modifier)
	
	# Apply forces to wheels
	left_wheel_force = left_wheel_speed * max_force
	right_wheel_force = right_wheel_speed * max_force
	
	# Apply the average force to the vehicle body
	engine_force = (left_wheel_force + right_wheel_force) / 2.0
	
	# Apply differential torque for realistic wheelchair turning
	var speed_difference = right_wheel_speed - left_wheel_speed
	if abs(speed_difference) > 0.01:
		var torque_strength = speed_difference * max_force * 0.02
		apply_torque_impulse(Vector3(0, torque_strength, 0))
	
	steering = 0.0

# Function to be called by AI controller for movement
func set_action(action: Array):
	if action.size() >= 2:
		current_action[0] = clamp(action[0], -1.0, 1.0)
		current_action[1] = clamp(action[1], -1.0, 1.0)
		# Remove debug print to reduce console spam during training
		# print("Action set: ", current_action)

func _on_target_body_entered(body: Node3D) -> void:
	if not current_episode_metrics.target_reached:  # Only record first time reaching target
		print("Target collision detected!")
		current_episode_metrics.target_reached = true
		current_episode_metrics.time_to_target = movement_data.episode_time
		print("Time to reach target: %.2f seconds" % current_episode_metrics.time_to_target)
		
		# End episode with positive reward when target is reached
		game_over(10)

func get_movement_summary():
	# Simple summary of movement quality
	var avg_speed = 0.0
	if movement_data.speeds.size() > 0:
		for speed in movement_data.speeds:
			avg_speed += speed
		avg_speed = avg_speed / movement_data.speeds.size()
	
	var summary = {
		"total_distance": movement_data.total_distance,
		"episode_time": movement_data.episode_time,
		"average_speed": avg_speed,
		"smoothness": movement_data.smooth_score,  # Lower = smoother
		"data_points": movement_data.positions.size()
	}
	
	return summary

func reset_movement_data():
	movement_data = {
		"positions": [],
		"times": [],
		"speeds": [],
		"smooth_score": 0.0,
		"total_distance": 0.0,
		"episode_time": 0.0
	}
	last_position = global_position
	last_speed = 0.0
	data_timer = 0.0
	
	# Reset path data for new episode
	episode_path_data.clear()
	path_timer = 0.0

func save_successful_episode_path():
	"""Save the complete movement path for successful episodes only"""
	
	if not current_episode_metrics.target_reached or episode_path_data.size() == 0:
		return  # Only save paths for successful episodes
	
	var file_path = "user://successful_episode_paths.csv"
	var file = FileAccess.open(file_path, FileAccess.WRITE if not FileAccess.file_exists(file_path) else FileAccess.READ_WRITE)
	
	if file:
		# Add header if file is new
		if file.get_length() == 0:
			file.store_line("episode,start_pos_id,target_pos_id,start_x,start_z,target_x,target_z,time_step,path_x,path_z,speed,heading,distance_to_target")
		
		file.seek_end()
		
		var episode_num = ai_controller.n_steps
		var start_pos = start_positions[current_start_id]
		var target_pos = target_positions[current_target_id]
		
		# Write each path point as a separate row
		for i in range(episode_path_data.size()):
			var path_point = episode_path_data[i]
			var distance_to_target = Vector2(path_point.x, path_point.z).distance_to(Vector2(target_pos.x, target_pos.z))
			
			var line = "%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.3f,%.2f" % [
				episode_num,
				current_start_id,
				current_target_id,
				start_pos.x, start_pos.z,
				target_pos.x, target_pos.z,
				path_point.time,
				path_point.x, path_point.z,
				path_point.speed,
				path_point.heading,
				distance_to_target
			]
			file.store_line(line)
		
		file.close()
		print("Successful episode path saved with %d data points" % episode_path_data.size())

func save_movement_summary_for_successful_episodes():
	"""Save a condensed summary of successful episodes for quick analysis"""
	
	if not current_episode_metrics.target_reached:
		return  # Only save summaries for successful episodes
	
	var file_path = "user://successful_episode_summaries.csv"
	var file = FileAccess.open(file_path, FileAccess.WRITE if not FileAccess.file_exists(file_path) else FileAccess.READ_WRITE)
	
	if file:
		# Add header if file is new
		if file.get_length() == 0:
			file.store_line("episode,start_pos_id,target_pos_id,time_to_target,total_distance,avg_speed,smoothness,path_efficiency,accessibility_score,num_path_points")
		
		file.seek_end()
		
		var episode_num = ai_controller.n_steps
		var summary = get_movement_summary()
		
		# Calculate path efficiency (straight line distance vs actual distance traveled)
		var straight_line_distance = Vector2(start_positions[current_start_id].x, start_positions[current_start_id].z).distance_to(Vector2(target_positions[current_target_id].x, target_positions[current_target_id].z))
		var path_efficiency = straight_line_distance / summary.total_distance if summary.total_distance > 0 else 0.0
		
		var line = "%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.3f,%.2f,%d" % [
			episode_num,
			current_start_id,
			current_target_id,
			current_episode_metrics.time_to_target,
			summary.total_distance,
			summary.average_speed,
			summary.smoothness,
			path_efficiency,
			current_episode_metrics.overall_score,
			episode_path_data.size()
		]
		file.store_line(line)
		file.close()

func initialize_accessibility_tracking():
	"""Initialize all tracking variables for accessibility metrics"""
	total_episodes = 0
	successful_episodes = 0
	target_reach_times = []
	episode_start_time = Time.get_time_dict_from_system()
	
	# Initialize current episode tracking
	reset_episode_metrics()

func reset_episode_metrics():
	"""Reset tracking for the current episode"""
	current_episode_metrics = {
		"target_reached": false,
		"time_to_target": 0.0,
		"episode_fluidity_score": 0.0,
		"episode_efficiency_score": 0.0,
		"episode_completion_score": 0.0
	}

func calculate_dynamic_accessibility_score():
	"""
	Calculate comprehensive accessibility score for CURRENT EPISODE ONLY
	Returns score from 0-75 (higher = more accessible)
	"""
	
	# 1. NAVIGATION EFFICIENCY (0-25 points) - Current episode only
	var efficiency_score = calculate_current_episode_efficiency()
	
	# 2. MOVEMENT FLUIDITY (0-25 points) - Current episode only
	var fluidity_score = calculate_current_episode_fluidity()
	
	# 3. TASK COMPLETION (0-25 points) - Binary: 25 if reached, 0 if not
	var completion_score = calculate_current_episode_completion()
	
	# Store individual metrics
	current_episode_metrics.episode_efficiency_score = efficiency_score
	current_episode_metrics.episode_fluidity_score = fluidity_score
	current_episode_metrics.episode_completion_score = completion_score
	
	# Calculate overall score for this episode
	current_episode_metrics.overall_score = efficiency_score + fluidity_score + completion_score
	
	return current_episode_metrics.overall_score

func calculate_current_episode_efficiency() -> float:
	"""Calculate navigation efficiency for current episode only (0-25)"""
	
	# If target was reached, use time to target
	var time_to_target
	if current_episode_metrics.target_reached and current_episode_metrics.time_to_target > 0:
		time_to_target = current_episode_metrics.time_to_target
	else:
		# If target not reached, use full episode time as penalty
		time_to_target = movement_data.episode_time
	
	# Define ideal and maximum acceptable times (in seconds)
	var ideal_time = 15.0      # Very good accessibility
	var max_time = 120.0       # Still acceptable accessibility
	
	# Calculate efficiency score (lower time = higher score)
	var efficiency_ratio = 1.0 - ((time_to_target - ideal_time) / (max_time - ideal_time))
	efficiency_ratio = clamp(efficiency_ratio, 0.0, 1.0)
	
	return efficiency_ratio * 25.0

func calculate_current_episode_fluidity() -> float:
	"""Calculate movement fluidity for current episode only (0-25)"""
	
	# Use the movement data from current episode
	if movement_data.speeds.size() == 0:
		return 0.0
	
	# Calculate average speed for this episode
	var total_speed = 0.0
	for speed in movement_data.speeds:
		total_speed += speed
	var avg_speed = total_speed / movement_data.speeds.size()
	
	# Calculate smoothness penalty (lower = better)
	var smoothness_penalty = movement_data.smooth_score / movement_data.speeds.size() if movement_data.speeds.size() > 0 else 0.0
	
	# Define speed and smoothness thresholds
	var ideal_speed = 1.2      # Good movement speed (m/s)
	var min_speed = 0.2        # Minimum acceptable speed
	var max_smoothness_penalty = 2.0  # Maximum acceptable jerkiness
	
	# Calculate speed component (0-15 points)
	var speed_ratio = (avg_speed - min_speed) / (ideal_speed - min_speed)
	speed_ratio = clamp(speed_ratio, 0.0, 1.0)
	var speed_score = speed_ratio * 15.0
	
	# Calculate smoothness component (0-10 points)
	var smoothness_ratio = 1.0 - (smoothness_penalty / max_smoothness_penalty)
	smoothness_ratio = clamp(smoothness_ratio, 0.0, 1.0)
	var smoothness_score = smoothness_ratio * 10.0
	
	return speed_score + smoothness_score

func calculate_current_episode_completion() -> float:
	"""Calculate task completion for current episode (0 or 25 points)"""
	
	# Binary score: 25 if target reached, 0 if not
	if current_episode_metrics.target_reached:
		return 25.0
	else:
		return 0.0

func update_episode_tracking(reached_target: bool, episode_time: float):
	"""Update tracking data when an episode ends"""
	total_episodes += 1
	
	if reached_target:
		successful_episodes += 1
		if current_episode_metrics.time_to_target > 0:
			target_reach_times.append(current_episode_metrics.time_to_target)
		else:
			target_reach_times.append(episode_time)  # Fallback
		
		# Keep only recent times (last 50 episodes) for overall statistics
		if target_reach_times.size() > 50:
			target_reach_times.pop_front()

func save_accessibility_metrics():
	"""Save comprehensive accessibility metrics to file with position data"""
	var score = calculate_dynamic_accessibility_score()
	
	var file_path = "user://accessibility_metrics.csv"
	var file = FileAccess.open(file_path, FileAccess.WRITE if not FileAccess.file_exists(file_path) else FileAccess.READ_WRITE)
	
	if file:
		# Updated header with position information
		if file.get_length() == 0:
			file.store_line("episode,overall_score,navigation_efficiency,movement_fluidity,task_completion,target_reached,time_to_target,start_pos_id,target_pos_id,start_x,start_z,target_x,target_z,distance_to_target,total_episodes,success_rate")
		
		file.seek_end()
		
		var success_rate = float(successful_episodes) / total_episodes if total_episodes > 0 else 0.0
		var start_pos = start_positions[current_start_id]
		var target_pos = target_positions[current_target_id]
		
		var line = "%d,%.2f,%.2f,%.2f,%.2f,%s,%.2f,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f,%d,%.2f" % [
			ai_controller.n_steps,
			current_episode_metrics.overall_score,
			current_episode_metrics.episode_efficiency_score,
			current_episode_metrics.episode_fluidity_score,
			current_episode_metrics.episode_completion_score,
			"YES" if current_episode_metrics.target_reached else "NO",
			current_episode_metrics.time_to_target,
			current_start_id,
			current_target_id,
			start_pos.x, start_pos.z,
			target_pos.x, target_pos.z,
			initial_distance_to_target,
			total_episodes,
			success_rate * 100.0
		]
		file.store_line(line)
		file.close()
		
		print("=== EPISODE ACCESSIBILITY METRICS ===")
		print("Overall Score: %.1f/75" % current_episode_metrics.overall_score)
		print("  Navigation Efficiency: %.1f/25" % current_episode_metrics.episode_efficiency_score)  
		print("  Movement Fluidity: %.1f/25" % current_episode_metrics.episode_fluidity_score)
		print("  Task Completion: %.1f/25" % current_episode_metrics.episode_completion_score)
		print("Start Position: %d, Target Position: %d" % [current_start_id, current_target_id])
		print("Distance to Target: %.2f m" % initial_distance_to_target)
		print("Target Reached: %s" % ("YES" if current_episode_metrics.target_reached else "NO"))
		if current_episode_metrics.target_reached:
			print("Time to Target: %.2f seconds" % current_episode_metrics.time_to_target)
		print("Rating: %s" % get_accessibility_rating(current_episode_metrics.overall_score))
		print("=====================================")


func get_accessibility_rating(score: float) -> String:
	"""Convert numerical score to human-readable rating (0-75 scale)"""
	if score >= 60.0:  # 80% of 75
		return "EXCELLENT"
	elif score >= 48.75:  # 65% of 75
		return "GOOD"
	elif score >= 37.5:  # 50% of 75
		return "FAIR"
	elif score >= 26.25:  # 35% of 75
		return "POOR"
	else:
		return "VERY POOR"


func game_over(reward: float = 0):
	
	# Update episode tracking
	update_episode_tracking(reached_target, movement_data.episode_time)
	
	# Calculate and save metrics every 10 episodes
	if reward == 10:
		var summary = get_movement_summary()
		var spatial_summary = get_accessibility_summary()
		save_accessibility_metrics()
		save_movement_data(summary)
		save_accessibility_data()
		save_successful_episode_path()
		save_movement_summary_for_successful_episodes()

	# Reset for next episode
	ai_controller.reward += reward
	ai_controller.done = true
	ai_controller.reset()
	
	# Reset wheelchair and movement data
	reached_target = false
	transform = initial_transform
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	current_step = 0
	stuck_counter = 0
	reset_movement_data()
	reset_episode_metrics()
	randomize_positions()

func save_movement_data(summary):
	# Simple CSV format for easy analysis
	var file_path = "user://movement_data.csv"
	var file = FileAccess.open(file_path, FileAccess.WRITE if not FileAccess.file_exists(file_path) else FileAccess.READ_WRITE)
	
	if file:
		# Add header if file is new
		if file.get_length() == 0:
			file.store_line("episode,total_distance,episode_time,average_speed,smoothness,data_points,reward")
		
		# Go to end of file
		file.seek_end()
		
		# Add episode data
		var episode_num = ai_controller.n_steps  # Use step count as episode identifier
		var line = "%d,%.2f,%.2f,%.2f,%.2f,%d,%.2f" % [
			episode_num,
			summary.total_distance,
			summary.episode_time, 
			summary.average_speed,
			summary.smoothness,
			summary.data_points,
			ai_controller.reward
		]
		file.store_line(line)
		file.close()
		#print("Movement data saved to: ", file_path)

func initialize_accessibility_grid():
	# Create empty grid
	accessibility_grid.clear()
	#print("Accessibility grid initialized")

func grid_position_from_world(world_pos: Vector3) -> Vector2i:
	# Convert world position to grid coordinates
	var grid_x = int(world_pos.x / grid_size)
	var grid_z = int(world_pos.z / grid_size)
	return Vector2i(grid_x, grid_z)

func collect_movement_data(delta):
	data_timer += delta
	path_timer += delta
	movement_data.episode_time += delta
	
	# Track spatial accessibility
	update_accessibility_grid()
	
	# Collect path data for successful episodes at different interval
	if path_timer >= path_collection_interval:
		var current_pos = global_position
		var current_speed = linear_velocity.length()
		var current_rotation = rotation.y  # Y-axis rotation (heading)
		
		# Store path data point
		episode_path_data.append({
			"time": movement_data.episode_time,
			"x": current_pos.x,
			"z": current_pos.z,
			"speed": current_speed,
			"heading": current_rotation
		})
		
		path_timer = 0.0
	
	# Only collect detailed movement data at original intervals
	if data_timer >= data_collection_interval:
		var current_pos = global_position
		var current_speed = linear_velocity.length()
		
		# Store basic data
		movement_data.positions.append(current_pos)
		movement_data.times.append(movement_data.episode_time)
		movement_data.speeds.append(current_speed)
		
		# Calculate distance traveled
		var distance_step = current_pos.distance_to(last_position)
		movement_data.total_distance += distance_step
		
		# Calculate smoothness
		var speed_change = abs(current_speed - last_speed)
		movement_data.smooth_score += speed_change
		
		# Update for next frame
		last_position = current_pos
		last_speed = current_speed
		data_timer = 0.0

func update_accessibility_grid():
	var world_pos = global_position
	var grid_pos = grid_position_from_world(world_pos)
	
	# Skip if out of bounds
	if world_pos.x < area_bounds.min_x or world_pos.x > area_bounds.max_x:
		return
	if world_pos.z < area_bounds.min_z or world_pos.z > area_bounds.max_z:
		return
	
	# Initialize grid cell if it doesn't exist
	if not accessibility_grid.has(grid_pos):
		accessibility_grid[grid_pos] = {
			"visit_count": 0,
			"total_time": 0.0,
			"avg_speed": 0.0,
			"accessibility_score": 0.0
		}
	
	# Update grid cell data
	var cell = accessibility_grid[grid_pos]
	cell.visit_count += 1
	cell.total_time += get_physics_process_delta_time()
	
	# Calculate average speed in this cell
	var current_speed = linear_velocity.length()
	cell.avg_speed = (cell.avg_speed * (cell.visit_count - 1) + current_speed) / cell.visit_count
	
	# Simple accessibility score: higher speed = more accessible
	cell.accessibility_score = cell.avg_speed * 10.0  # Scale for readability

func get_accessibility_summary():
	var total_cells_visited = accessibility_grid.size()
	var high_accessibility_cells = 0
	var low_accessibility_cells = 0
	var total_accessibility = 0.0
	
	for grid_pos in accessibility_grid:
		var cell = accessibility_grid[grid_pos]
		total_accessibility += cell.accessibility_score
		
		# Count high/low accessibility areas (arbitrary thresholds)
		if cell.accessibility_score > 5.0:
			high_accessibility_cells += 1
		elif cell.accessibility_score < 2.0:
			low_accessibility_cells += 1
	
	var avg_accessibility = total_accessibility / total_cells_visited if total_cells_visited > 0 else 0.0
	
	return {
		"total_areas_visited": total_cells_visited,
		"high_accessibility_areas": high_accessibility_cells,
		"low_accessibility_areas": low_accessibility_cells,
		"average_accessibility": avg_accessibility
	}

func save_accessibility_data():
	var spatial_summary = get_accessibility_summary()
	var file_path = "user://accessibility_data.csv"
	var file = FileAccess.open(file_path, FileAccess.WRITE if not FileAccess.file_exists(file_path) else FileAccess.READ_WRITE)
	
	if file:
		# Add header if file is new
		if file.get_length() == 0:
			file.store_line("episode,areas_visited,high_access_areas,low_access_areas,avg_accessibility")
		
		# Go to end of file  
		file.seek_end()
		
		# Add spatial data
		var episode_num = ai_controller.n_steps
		var line = "%d,%d,%d,%d,%.2f" % [
			episode_num,
			spatial_summary.total_areas_visited,
			spatial_summary.high_accessibility_areas,
			spatial_summary.low_accessibility_areas,
			spatial_summary.average_accessibility
		]
		file.store_line(line)
		file.close()

# Add this method to your wheelchair.gd class
func update_sensors_for_new_target():
	"""Update all sensors when target position changes"""
	
	# Update the AI controller's reference to the current distance
	if ai_controller:
		# Reset the previous distance tracker in the reward system
		if ai_controller.has_method("update_target_distance"):
			ai_controller.update_target_distance()
		
		# Update position sensor if it has an update method
		var position_sensor = ai_controller.get_node("PositionSensor3D")
		if position_sensor and position_sensor.has_method("update_target"):
			position_sensor.update_target()
		
		# Update approach reward sensor
		var approach_reward = ai_controller.get_node("ApproachNodeReward3D")
		if approach_reward and approach_reward.has_method("reset"):
			approach_reward.reset()

func randomize_positions():
	"""Randomize start and target positions for diverse training with equal probability"""
	
	if not use_position_randomization:
		# Use original positions
		current_start_id = 0
		current_target_id = 0
	else:
		# Always randomize positions when randomization is enabled
		# Each position has equal probability of being selected
		current_start_id = randi() % start_positions.size()
		current_target_id = randi() % target_positions.size()
		
		# Ensure minimum distance between start and target (avoid too easy scenarios)
		var attempts = 0
		var max_attempts = 20  # Increased attempts to ensure better coverage
		var min_distance = 4.0
		
		while (start_positions[current_start_id].distance_to(target_positions[current_target_id]) < min_distance 
			   and attempts < max_attempts):
			# Re-randomize target position while keeping start position
			current_target_id = randi() % target_positions.size()
			attempts += 1
		
		# If we can't find a valid combination after max_attempts, 
		# allow the current selection (prevents infinite loops)
		if attempts >= max_attempts:
			print("Warning: Could not find position combination with minimum distance ", min_distance, 
				  ". Using current selection: start_id=", current_start_id, " target_id=", current_target_id)
	
	# Apply the selected positions
	var new_start_pos = start_positions[current_start_id]
	var new_target_pos = target_positions[current_target_id]
	
	# Set wheelchair position
	global_position = new_start_pos
	transform.origin = new_start_pos
	initial_transform.origin = new_start_pos
	
	# Set target position
	if target:
		target.global_position = new_target_pos
	
	# Update distance calculation
	if target:
		initial_distance_to_target = global_position.distance_to(target.global_position)
		last_distance_to_target = initial_distance_to_target
	
	# CRITICAL: Update all sensors with new target position
	update_sensors_for_new_target()
	
	# Optional: Print selection for debugging/logging
	print("Episode positions selected: start_id=", current_start_id, " target_id=", current_target_id,
		  " distance=", "%.2f" % start_positions[current_start_id].distance_to(target_positions[current_target_id]))
