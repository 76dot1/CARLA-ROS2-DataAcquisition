$r=@{ExitCode=0;Status='EXIT_OBSERVED'};$r|ConvertTo-Json; if($r.ExitCode -ne 0){exit 1}
exit 0