exec(open('test_click.py').read().split("mm = hz.minimap")[0])
visits = [50, 650, 1499]
can = np.ones(len(route), bool); can[640:660] = False
hz.scenario(can, visits)
for j in hz.jets: print(j.key, j.kind, 'trigger at', np.round(j.trigger_xy,1), 'path', j.path[0].round(1), '->', j.path[-1].round(1))
print('walkers', [(w.key, w.start.round(1)) for w in hz.walkers])
print('stretch', H.Hazards._stretches(np.array([1,1,0,1,1,1,0,1],bool), 0, 8, 2))
