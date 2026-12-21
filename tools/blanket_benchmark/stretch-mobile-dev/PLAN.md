Drive parallel to the bed before attempting a loaded carry. New dev seed
171052, parked bedside stance, no attachment, MuJoCo wheel actions only
(not teleportation). The bed long axis in this scene is world y. Advance
only for at least 7 cm along-bed travel in <=36 steps, no more than 1.5 cm
cross-bed drift, >=2 cm signed geometry clearance for person and non-floor
furniture, and no sampled robot–person contact above 1 N. Otherwise record
the measured stop and do not attempt a loaded carry in this configuration.
