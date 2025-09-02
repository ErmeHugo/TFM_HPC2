extends AIController3D

@onready var wheelchair: Wheelchair = get_parent()

@onready var raycast_sensor := $RayCastSensor3D
@onready var position_sensor := $PositionSensor3D
@onready var approach_goal_reward := $ApproachNodeReward3D

# Get target reference
@onready var target = get_node("../Target")

func _physics_process(delta):
	n_steps += 1

func get_obs() -> Dictionary:
	var obs: Array
	obs.append_array(raycast_sensor.get_observation())
	obs.append_array(position_sensor.get_observation())
	return {"obs": obs}

func get_reward() -> float:
	reward += approach_goal_reward.get_reward()
	return reward

func get_action_space():
	return {
		"forward_input": {
			"size": 1,
			"action_type": "continuous"
		},
		"turn_input": {
			"size": 1, 
			"action_type": "continuous"
		}
	}

func set_action(action):
	var action_array = [action.get("forward_input", [0.0])[0], action.get("turn_input", [0.0])[0]]
	
	if action_array.size() >= 2:
		var forward_input = clamp(action_array[0], -1.0, 1.0)
		var turn_input = clamp(action_array[1], -1.0, 1.0)
		
		wheelchair.set_action([forward_input, turn_input])

func update_target_distance():
	"""Called when target position changes to reset distance tracking"""
	if target:
		# Reset any distance-based tracking in approach_goal_reward
		approach_goal_reward.reset()

func reset():
	super.reset()
	approach_goal_reward.reset()
	
	# Make sure sensors are updated after reset
	if target:
		# Update position sensor target reference
		if position_sensor.has_method("set_target"):
			position_sensor.set_target(target)
		elif position_sensor.has_method("update_target"):
			position_sensor.update_target()
		
		# Update approach reward target reference  
		if approach_goal_reward.has_method("set_target_node"):
			approach_goal_reward.set_target_node(target)
		elif approach_goal_reward.has_method("update_target"):
			approach_goal_reward.update_target()
