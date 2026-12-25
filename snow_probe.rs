    // The COM debug directory points to the main loop and keyboard latches.
    use marty_common::types::keys::MartyKey;
    let ptr=|i:usize|u16::from_le_bytes([signature[15+i*2],signature[16+i*2]]) as usize;
    let mut stores=[false;65536];
    for s in env::var("RGB_STORE").unwrap().split(',') {stores[s.parse::<usize>().unwrap()]=true;}
    let fallback=env::var("RGB_FALLBACK").unwrap().parse::<usize>().unwrap();
    let mut gated=0;
    let mut write=0;
    let mut base=0;
    let mut entered=0;
    let mut active=0;
    let mut writes=0;
    let mut active_end=0;
    let mut end=0;
    let goal=env::var("RGB_FRAMES").map_or(120,|s|s.parse::<u32>().unwrap().max(40));
    let mut frames=0u32;
    let mut pause_start=0;
    let mut pause_cycles=0;
    let mut completed=0;
    let mut retries=0;
    let mut last_draw=0;
    let mut restarting=false;
    let mut start=0;
    let mut main=0;
    let mut straddle=0;
    let mut worst=0;
    let mut delivering=false;
    let mut before=false;
    let mut previous_pos=(0,0);
    let mut quitting=false;
    let mut paused=0;
    let mut stage=0;
    let mut after=0;
    let mut positions=std::collections::BTreeMap::new();
    while machine.cpu_cycles()<250_000_000 {
        let now=machine.cpu_cycles();
        let cs=machine.cpu().get_register16(Register16::CS) as usize*16;
        let ip=machine.cpu().flat_ip() as usize;
        let pc=ip.wrapping_sub(cs);
        if base==0 && pc==256 && (0..15).all(|i|machine.bus().peek_u8(ip+i).unwrap()==signature[i]) {base=cs;}
        if base!=0 && cs==base {
            let word=|i:usize|u16::from_le_bytes([machine.bus().peek_u8(base+i).unwrap(),machine.bus().peek_u8(base+i+1).unwrap()]) as usize;
            let var=|i:usize|word(ptr(i));
            if pc==ptr(16) && entered==0 {
                println!("title cycles={now}"); entered=now; machine.key_press(MartyKey::Enter,Default::default());
            } else if entered>1 && now-entered>350000 {
                machine.key_release(MartyKey::Enter); entered=1;
            } else if pc==ptr(28) && !quitting {
                retries+=1; restarting=true; entered=now;
                machine.key_press(MartyKey::Enter,Default::default());
            } else if fallback!=0 && pc==fallback {
                gated+=1;
            } else if pc<65536 && stores[pc] {
                write=pc;
                let v=machine.bus().primary_video().unwrap();
                before=v.sync().2;
                previous_pos=v.beam_pos().unwrap();
                writes+=1;
                if before {active+=1;}
                delivering=true;
            } else if delivering && pc==write+1 {
                completed+=1;
                let v=machine.bus().primary_video().unwrap();
                let pos=v.beam_pos().unwrap();
                if v.sync().2 {
                    active_end+=1;
                    if active_end<9 {println!("active end {previous_pos:?} -> {pos:?}");}
                }
                if before!=v.sync().2 {straddle+=1;}
                *positions.entry(pos.0/32).or_insert(0u32)+=1;
                delivering=false;
            } else if pc==ptr(14) {
                if stage==4 && pause_cycles==0 {pause_cycles=now-pause_start;}
                if restarting {pause_cycles+=now-last_draw; restarting=false;}
                start=now;
                if main==0 {main=now;}
                let y=var(3);
                machine.bus_mut().write_u8(base+ptr(12)+0x48, (y>=52 && frames%18<9) as u8,0).unwrap();
                machine.bus_mut().write_u8(base+ptr(12)+0x50, (y<80 && frames%18>=9) as u8,0).unwrap();
                if frames%9==2 {machine.bus_mut().write_u8(base+ptr(26),1,0).unwrap();}
            } else if pc==ptr(15) {
                last_draw=now;
                frames+=1;
                worst=worst.max(now-start);
                if frames<=4 || frames%10==0 {println!("draw {frames} logic={} cycles={} writes={writes} active={active} end={active_end}",var(1),now-start);}
                if frames==12 && stage==0 {
                    pause_start=now;
                    machine.key_press(MartyKey::KeyP,Default::default()); stage=1; paused=now;
                } else if frames>=goal && !quitting {
                    end=now;
                    machine.key_press(MartyKey::Escape,Default::default());quitting=true;
                }
            } else if stage==1 && now-paused>300000 {
                machine.key_release(MartyKey::KeyP);stage=2;
            } else if stage==2 && machine.bus().peek_u8(base+ptr(13)).unwrap()==2 {
                if after==0 {after=now;}
                if now-after>450000 {machine.key_press(MartyKey::KeyP,Default::default());stage=3;paused=now;}
            } else if stage==3 && now-paused>300000 {
                machine.key_release(MartyKey::KeyP);stage=4;
            }
            if machine.bus().peek_u8(ip).unwrap()==0xcd && machine.bus().peek_u8(ip+1).unwrap()==0x21 && machine.cpu().get_register8(Register8::AH)==0x4c {
                println!("frames={frames} logic={} elapsed={} worst={worst} pause={stage} retries={retries} fallback={gated} stores={writes} active={active} active_end={active_end} straddle={straddle} mode={}",machine.bus().peek_u8(base+ptr(1)).unwrap(),end-main,machine.bus().peek_u8(0x449).unwrap());
                println!("active play {:.2} redraws/s",frames as f64*machine.get_cpu_mhz()*1e6/(end-main-pause_cycles) as f64);
                println!("end X / 32: {positions:?}");
                assert!(frames>=goal && writes>0 && stage==4 && pause_cycles>0);
                assert_eq!(completed,writes);
                if env::var_os("CHECK_BLANK").is_some(){assert_eq!(active+active_end+straddle+gated,0);}
                return;
            }
        }
        machine.run(1,&mut control);
    }
    panic!("timeout");
}

