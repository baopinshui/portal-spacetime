# Run with pwsh -STA -File portal_nr\monitor.ps1 full_05
param([Parameter(Mandatory=$true)][ValidatePattern('^full_[0-9]+$')][string]$Run)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework
$launch = Get-Content -LiteralPath (Join-Path $PSScriptRoot "logs\$Run\launch.json") -Raw -Encoding utf8 |
    ConvertFrom-Json -DateKind String
$start = [DateTimeOffset]::Parse(($launch.origin_time ?? $launch.launch_time))
$goal = [double]$launch.target_t
$openEnded = $goal -le 0 -and $launch.until_limit
if ($goal -le 0 -and !$openEnded) {throw 'Missing time target or until_limit.'}
[xml]$xaml=@'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
 Width="492" SizeToContent="Height" ResizeMode="CanMinimize" WindowStartupLocation="CenterScreen"
 Background="#141B26" Foreground="#F2F6FD" FontFamily="Microsoft YaHei UI" FontSize="14"
 UseLayoutRounding="True" TextOptions.TextFormattingMode="Display">
 <Window.Resources>
  <Style TargetType="TextBlock" x:Key="Muted" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">
   <Setter Property="Foreground" Value="#AEC0D7"/><Setter Property="FontSize" Value="13"/>
  </Style>
 </Window.Resources>
 <StackPanel Margin="26,22">
  <DockPanel>
   <TextBlock Name="State" DockPanel.Dock="Right" Foreground="#62E3BD" FontWeight="SemiBold"/>
   <TextBlock Name="TitleLine" FontWeight="SemiBold" FontSize="17"/>
  </DockPanel>
  <TextBlock Name="ConfigLine" Margin="0,6,0,19" Style="{StaticResource Muted}"/>
  <DockPanel>
   <TextBlock Name="Steps" DockPanel.Dock="Right" VerticalAlignment="Center" FontSize="17"/>
   <TextBlock Name="Fraction" FontFamily="Segoe UI" FontWeight="SemiBold" FontSize="42"/>
  </DockPanel>
  <Grid Name="ProgressTrack" Height="10" Margin="0,9,0,12">
   <Border Background="#344357" CornerRadius="5"/>
   <Border Name="Fill" Background="#62E3BD" CornerRadius="5" HorizontalAlignment="Left"/>
  </Grid>
  <DockPanel>
   <TextBlock Name="Dt" DockPanel.Dock="Right" Foreground="#AEC0D7" FontFamily="Consolas" FontSize="16"/>
   <TextBlock Name="Time" FontFamily="Consolas" FontSize="17"/>
  </DockPanel>
  <DockPanel Name="QueueLine" Visibility="Collapsed" Margin="0,9,0,0">
   <TextBlock Name="Pending" DockPanel.Dock="Right" Foreground="#AEC0D7"/>
   <TextBlock Name="Published" Foreground="#62E3BD"/>
  </DockPanel>
  <TextBlock Name="Constraints" Style="{StaticResource Muted}" TextWrapping="Wrap" Visibility="Collapsed" Margin="0,10,0,0"/>
  <UniformGrid Columns="3" Margin="0,24,0,20">
   <TextBlock Text="已用时间" Style="{StaticResource Muted}"/>
   <TextBlock Name="EtaLabel" Text="预计剩余" Style="{StaticResource Muted}"/>
   <TextBlock Name="DiskLabel" Text="写入量" Style="{StaticResource Muted}"/>
   <TextBlock Name="Elapsed" FontSize="19" FontFamily="Consolas" Margin="0,5,0,0"/>
   <TextBlock Name="Eta" FontSize="19" FontFamily="Consolas" Margin="0,5,0,0"/>
   <TextBlock Name="Disk" FontSize="19" FontFamily="Consolas" Margin="0,5,0,0"/>
  </UniformGrid>
  <Border BorderThickness="0,1,0,0" BorderBrush="#354052" Padding="0,14,0,0">
   <TextBlock Name="Note" Style="{StaticResource Muted}" TextWrapping="Wrap"/>
  </Border>
 </StackPanel>
</Window>
'@
$view=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($xaml))
$ui=@{}
foreach($node in $xaml.SelectNodes('//*[@Name]')){$ui[$node.Name]=$view.FindName($node.Name)}
$series=if ($launch.predecessor) {"$($launch.predecessor) → $Run"} else {$Run}
$ui.TitleLine.Text="传送门  $($launch.version)    ·    $series"
$ui.ConfigLine.Text='R = {0}      a = {1}      h = {2:F6}      c = 1' -f $launch.radius_m,$launch.a_m,$launch.h_m
$pipelineLog=@{}
if($launch.pipeline){$ui.QueueLine.Visibility='Visible'}
if($openEnded){
    $ui.ProgressTrack.Visibility='Collapsed'
    $ui.EtaLabel.Text='磁盘剩余'
    $ui.DiskLabel.Text='本段写入量'
    $volume=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($launch.archive))
}
$samples=[Collections.Generic.Queue[object]]::new()
$timer=[Windows.Threading.DispatcherTimer]::new()
$timer.Interval=[TimeSpan]::FromSeconds(2)

function Read-LastRecord([string]$Path,[string]$Pattern){
    if(!$Path -or !(Test-Path -LiteralPath $Path -PathType Leaf)){return}
    $share=[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
    $file=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,$share)
    try{
        $file.Position=[Math]::Max([long]0,$file.Length-32768)
        $lines=([IO.StreamReader]::new($file).ReadToEnd()).Split([char]10)
        for($i=$lines.Count-1;$i -ge 0;$i--){
            if($lines[$i] -match $Pattern){return ($lines[$i] | ConvertFrom-Json)}
        }
    } finally {$file.Dispose()}
}
function Read-PipelineLog([string]$Path,[hashtable]$State,[bool]$Finished){
    # Follow the local log, including the initial checkpoint and short tails.
    # Do not poll the drive for frame directories or count a partial line.
    if(!(Test-Path -LiteralPath $Path -PathType Leaf)){return}
    $share=[IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete
    $file=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,$share)
    try{
        if($file.Length -lt [long]$State.position){$State.Clear()}
        if($file.Length -eq [long]$State.position){return}
        $file.Position=[long]$State.position
        $reader=[IO.StreamReader]::new($file,[Text.Encoding]::UTF8,$true,4096,$true)
        try{$text=$reader.ReadToEnd()}finally{$reader.Dispose()}
        $upto=if($Finished){$text.Length}else{$text.LastIndexOf([char]10)+1}
        if(!$upto){return}
        foreach($line in $text.Substring(0,$upto).Split([char]10)){
            if($line -match '^accepted (\d+) t=([-+0-9.eE]+) dt=([-+0-9.eE]+)\s*$'){
                # These two fields are already h*tau and h*delta_tau (c=1).
                $State.step=[long]$Matches[1]
                $State.t=[double]$Matches[2]
                $State.dt=[double]$Matches[3]
                if($null -eq $State.first){$State.first=$State.step}
            }elseif($line -match '^constraints (\d+) Q=([-+0-9.eE]+) weak=([-+0-9.eE]+)\s*$'){
                $State.checked=[long]$Matches[1]
                $State.ratio=[double]$Matches[2]
                $State.weak=[double]$Matches[3]
                $State.normal=$null
                $State.charge=$null
            }elseif($line -match '^normal (\d+) ratio=([-+0-9.eE]+) H='){
                if([long]$Matches[1] -eq $State.checked){$State.normal=[double]$Matches[2]}
            }elseif($line -match '^charge (\d+) plus=([-+0-9.eE]+) minus=([-+0-9.eE]+)\s*$'){
                if([long]$Matches[1] -eq $State.checked){$State.charge=@([double]$Matches[2],[double]$Matches[3])}
            }elseif($line -match '^published (\d+) bytes=(\d+) seconds=[-+0-9.eE]+ spilled=\d+(?: total=(\d+))?\s*$'){
                $State.published=[long]$Matches[1]
                $State.batches=[long]$State.batches+1
                $State.bytes=if($Matches.ContainsKey(3)){[long]$Matches[3]}else{[long]$State.bytes+[long]$Matches[2]}
            }elseif($line -match '^\{.*"stop":.*\}\s*$'){
                $State.end=$line | ConvertFrom-Json
            }
        }
        $State.position=$file.Position-[Text.Encoding]::UTF8.GetByteCount($text.Substring($upto))
    }finally{$file.Dispose()}
}
function Update-ProgressWindow {
    $now=[DateTimeOffset]::Now
    $alive=Get-Process -Id $launch.launcher_pid -ErrorAction SilentlyContinue
    $row=$null
    if($launch.pipeline){
        Read-PipelineLog $launch.stdout $pipelineLog (!$alive)
        $end=$pipelineLog.end
        $root=$launch.archive
        $pub=$pipelineLog.published
        if($null -ne $pipelineLog.checked){
            $ui.Constraints.Visibility='Visible'
            $ui.Constraints.Text='第 {0} 步   约束残差 / 源  {1:G4}%     局部平均后  {2:G4}%' -f $pipelineLog.checked,(100*$pipelineLog.ratio),(100*$pipelineLog.weak)
            $ui.Constraints.Foreground=if($pipelineLog.ratio -ge 1){'#FF8176'}elseif($pipelineLog.ratio -ge .1){'#FFC475'}else{'#AEC0D7'}
            if($null -ne $pipelineLog.normal){
                $ui.Constraints.Text+=("`n法向约束比  {0:G4}%" -f (100*$pipelineLog.normal))
                if($launch.quality_limit){
                    $ui.Constraints.Text+=('     法向或弱残差连续三次 ≥ {0:G4}% 时停算' -f (100*$launch.quality_limit))
                    if([Math]::Max($pipelineLog.normal,$pipelineLog.weak) -ge $launch.quality_limit){
                        $ui.Constraints.Foreground='#FF8176'
                    }
                }
            }
            if($null -ne $pipelineLog.charge){
                $ui.Constraints.Text+=("`n环向标签守恒量相对初始绝对积分的漂移     正相 {0:G3}%    负相 {1:G3}%" -f (100*$pipelineLog.charge[0]),(100*$pipelineLog.charge[1]))
            }
        }
        $step=$pipelineLog.step ?? $end.last
        $ui.Published.Text=if($null -eq $pub){'等待首个断点'}elseif($pipelineLog.batches -eq 1){
            "已落盘至第 $pub 步（起始断点）"
        }else{"已落盘至第 $pub 步"}
        if($null -ne $step){
            $row=@{step=$step;committed_before_log=[long]$pipelineLog.bytes}
            $t=[double]($pipelineLog.t ?? $end.t)
            $dt=$pipelineLog.dt
            $pending=if($null -ne $pub){[Math]::Max([long]0,($step-$pub))}else{$step-$pipelineLog.first+1}
            $ui.Pending.Text="待写入 $pending 步"
        }else{$ui.Pending.Text='待写入 —'}
    }else{
        $end=Read-LastRecord $launch.stdout '^\{.*"stop":.*\}\s*$'
        foreach($root in @($launch.archive,$launch.previous_archive)){
            if(!$root -or !(Test-Path -LiteralPath $root)){continue}
            foreach($seg in (Get-ChildItem -LiteralPath $root -Filter 'segment_*' -Directory | Sort-Object Name -Descending)){
                $file=Join-Path $seg.FullName 'steps.jsonl'
                if(Test-Path -LiteralPath $file){
                    $row=Read-LastRecord $file '^\{"step":.*\}\s*$'
                    if($row){break}
                }
            }
            if($row){break}
        }
        $t=[double]$row.tau*$launch.h_m
        $dt=$row.diagnostics.step_dt*$launch.h_m
    }
    if(!$row){
        $ui.State.Text='正在初始化'
        if($end -or !$alive){
            $timer.Stop()
            $ui.State.Text='已停止'
            $ui.State.Foreground='#FFC475'
            $ui.Note.Text=if($end){"停止原因  $($end.stop)"}else{'进程已退出，请查看 error.log'}
        }
        return
    }
    $fraction=if($openEnded){0.}else{$t/$goal}
    $used=($now-$start).TotalSeconds
    $samples.Enqueue(@{clock=$used;t=$t})
    while($samples.Count -gt 1 -and $samples.Peek().clock -lt ($used-90)){$null=$samples.Dequeue()}
    $first=$samples.Peek()
    $span=$used-$first.clock
    $rate=if($span -ge 40){($t-$first.t)/$span}else{$t/$used}
    $status='计算中'
    $note=if($span -ge 40){'按近期速度估算'}else{'按全程均速估算'}
    $eta=if($rate -gt 0 -and $goal -ge $t){[TimeSpan]::FromSeconds(($goal-$t)/$rate).ToString('hh\:mm\:ss')}else{'--:--:--'}
    if($end -or !$alive){
        $timer.Stop()
        $eta='--:--:--'
        if($end){
            $used=$end.elapsed_s
            $resumePath=Join-Path $PSScriptRoot "logs\$Run\resume.json"
            if($launch.predecessor -and (Test-Path -LiteralPath $resumePath -PathType Leaf)){
                $resume=Get-Content -LiteralPath $resumePath -Raw -Encoding utf8 | ConvertFrom-Json -DateKind String
                $used+=([DateTimeOffset]::Parse($resume.solver_start)-$start).TotalSeconds
            }
        }
        if($end.stop -eq 'target time'){
            $status='已完成'
            $eta='00:00:00'
            $note='已到达目标时刻，末帧和断点已保存'
        }else{
            $status='已停止'
            $ui.State.Foreground=$ui.Fill.Background='#FFC475'
            $note=if($end){"停止原因  $($end.stop)"}else{'进程已退出，请查看 error.log'}
        }
    }elseif($fraction -ge 1){$status='正在封存';$note='正在写入最后的存档'}
    elseif($root -eq $launch.previous_archive -and $row.early_finish){$status='交接中';$note='正在从同步断点续算'}
    $percent=if($openEnded){'t = {0:F6}' -f $t}else{'{0:F1}%' -f (100*$fraction)}
    $view.Title="传送门 $($launch.version)  ·  $percent  ·  $status  ·  第 $($row.step) 步"
    $ui.State.Text=$status
    $ui.Fraction.Text=$percent
    $ui.Fill.Width=([double]$view.Width-54)*$fraction
    $ui.Steps.Text=if($launch.pipeline){"已接受第 $($row.step) 步"}else{"第 $($row.step) 步"}
    if($openEnded){
        $ui.Time.Text=if($span -ge 40){'每小时推进 {0:G4}' -f ($rate*3600)}else{'正在估算速度'}
        $eta='{0:F1} GiB' -f ($volume.AvailableFreeSpace/1GB)
        if(!$end -and $alive){
            $note=if($launch.reserve_bytes -gt 0){
                '无目标时刻  ·  磁盘预留 {0:G} GiB' -f ($launch.reserve_bytes/1GB)
            }else{'无目标时刻  ·  仅留存档所需空间'}
        }
    }else{$ui.Time.Text='t = {0:F6} / {1:G}' -f $t,$goal}
    $ui.Dt.Text=if($null -eq $dt){'Δt = —'}else{'Δt = {0:G5}' -f $dt}
    $elapsed=[TimeSpan]::FromSeconds($used)
    $ui.Elapsed.Text='{0:00}:{1:00}:{2:00}' -f [Math]::Floor($elapsed.TotalHours),$elapsed.Minutes,$elapsed.Seconds
    $ui.Eta.Text=$eta
    $bytes=if($end){$end.archive_bytes}else{$row.committed_before_log}
    if(!$openEnded -and $launch.previous_stdout -and $root -eq $launch.archive){
        if(!$script:priorBytes){
            $previousEnd=Read-LastRecord $launch.previous_stdout '^\{.*"stop":.*\}\s*$'
            $script:priorBytes=$previousEnd.archive_bytes
        }
        $bytes+=$script:priorBytes
    }
    if($openEnded -and $root -ne $launch.archive){$bytes=0}
    $ui.Disk.Text='{0:F2} GB' -f ($bytes/1e9)
    $ui.Note.Text="$note    ·    更新于 $($now.ToString('HH:mm:ss'))"
}
$timer.Add_Tick({
    try{Update-ProgressWindow}
    catch{$ui.State.Text='正在重新读取';$ui.Note.Text=$_.Exception.Message}
})
$view.Add_Closed({$timer.Stop()})
$view.Title="传送门 $($launch.version)  ·  $Run"
Update-ProgressWindow
if($ui.State.Text -notin '已完成','已停止'){$timer.Start()}
$null=$view.ShowDialog()
