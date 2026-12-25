    use marty_common::types::keys::MartyKey;
    let ptr = |i:usize| u16::from_le_bytes([signature[15+i*2],signature[16+i*2]]) as usize;
    let mut base=0;
    let mut start=0;
    let mut first=0;
    let mut peak=0;
    let mut sum=0;
    let mut last_frac=0;
    let mut last_fuel=0;
    let mut travel=0usize;
    let mut min_energy=32;
    let mut min_magic=32;
    let mut next_roof=45;
    let mut roof_count=0;
    let mut last_throw=0;
    let mut previous=0;
    let mut title=false;
    let mut entered=0;
    let mut held=None;
    let mut fired=0;
    let mut last_house=0;
    let mut done=0;
    let mut paused=0;
    let mut released=0;
    let mut retried=0;
    let mode=env::var("PLAY").unwrap_or_default();
    let full=mode=="perfect" || mode=="sunrise";
    let velocity=|n:usize|2400+n.min(3600)+n.saturating_sub(3600)/16;
    let prefix=args[3].display().to_string();
    let screen=|m:&Machine,n:usize|{
        let buf:Vec<u8>=(0..16384).map(|i|m.bus().peek_u8(0xb8000+i).unwrap()).collect();
        fs::write(format!("{prefix}{n}.vram"),buf).unwrap()
    };
    while machine.cpu_cycles()<7_100_000_000 {
        let now=machine.cpu_cycles();
        let cs=machine.cpu().get_register16(Register16::CS) as usize*16;
        let ip=machine.cpu().flat_ip() as usize;
        let pc=ip.wrapping_sub(cs);
        if first==0 && now>125000000 {panic!("no start");}
        if base==0 && pc==256 && (0..15).all(|i|machine.bus().peek_u8(ip+i).unwrap()==signature[i]){
            base=cs;
            println!("DOS load {base:x} cycle {now}");
        }
        if base!=0 && cs==base {
            if pc==ptr(16) && !title {screen(&machine,0); title=true; entered=now; machine.key_press(MartyKey::Enter,Default::default());}
            if entered>0 && now-entered>350000 {machine.key_release(MartyKey::Enter);entered=0;}
            if released>0 && now-released>250000 {
                machine.key_release(MartyKey::KeyP);
                released=0;
            }
            if paused>0 && now-paused>2000000 {
                screen(&machine,9998);
                machine.key_press(MartyKey::KeyP,Default::default());
                released=now;
                paused=0;
            }
            let word=|i:usize|u16::from_le_bytes([machine.bus().peek_u8(base+i).unwrap(),machine.bus().peek_u8(base+i+1).unwrap()]) as usize;
            let var=|i:usize|word(ptr(i));
            if pc==ptr(14) {
                start=now;
                if first==0 { first=now; }
                let y=var(3);
                let n=var(1);
                let goal=var(10);
                if full {
                    // Inject the same arrow and Space latches as IRQ1. No edits to game state.
                    let keys=base+ptr(12);
                    let mut y2=y;
                    if var(9)<=75 {
                        if y+4<goal {y2+=3}
                        else if y>goal+4 {y2-=3}
                    }
                    let mut gy=y2+17;
                    let mut age=0;
                    while gy<138 {
                        age+=1;
                        gy+=4+age/4;
                    }
                    let future=travel+(n+1..=n+1+age).map(velocity).sum::<usize>();
                    let err=next_roof as i32-(future/2400+16+(age+1)/2) as i32;
                    let mut trigger=false;
                    if roof_count<1000 && err<=3 && (last_throw==0 || n+1>=last_throw+6) {
                        assert!(err>=-5);
                        roof_count+=1;
                        next_roof+=38;
                        trigger=mode=="perfect" || roof_count!=10;
                        last_throw=n+1;
                    }
                    machine.bus_mut().write_u8(keys+0x48,(y2<y) as u8,0).unwrap();
                    machine.bus_mut().write_u8(keys+0x50,(y2>y) as u8,0).unwrap();
                    machine.bus_mut().write_u8(base+ptr(26),trigger as u8,0).unwrap();
                    machine.run(1,&mut control);
                    continue;
                }
                let new=if mode=="idle" || mode=="hungry" {None} else if y+4<goal {Some(MartyKey::Numpad2)} else if y>goal+4 {Some(MartyKey::Numpad8)} else {None};
                let mut shoot=false;
                if mode=="hungry" {
                    for j in 0..3 {
                        let h=ptr(8)+6*j;
                        let x=word(h) as i16;
                        let mut gy=y+17;
                        let mut age=0;
                        let mut gx=var(2)+6;
                        while gy<138 {
                            age+=1;
                            gy+=4+age/4;
                            gx+=age%2;
                        }
                        // XT keyboard events typically take effect the following tick.
                        let lead=(travel%2400+(n+1..=n+age+2).map(velocity).sum::<usize>())/2400;
                        let error=x-(lead+gx) as i16;
                        let ord=word(h+2);
                        if ord>last_house && (-3..=1).contains(&error) {
                            last_house=ord;
                            shoot=true;
                        }
                    }
                }
                if mode=="pause" && n==10 {
                    machine.key_press(MartyKey::KeyP,Default::default());
                    released=now;
                    paused=now;
                }
                if held!=new {
                    if let Some(key)=held {machine.key_release(key);}
                    if let Some(key)=new {machine.key_press(key,Default::default());}
                    held=new;
                }
                if fired>0 && n>fired {machine.key_release(MartyKey::Space); fired=0;}
                if shoot {machine.key_press(MartyKey::Space,Default::default());fired=n+1;}
            }
            else if pc==ptr(15) {
                let n=var(1);
                peak=peak.max(now-start);
                sum+=now-start;
                if n==1 || n%50==0 || previous!=var(7) {println!("frame {n} t={} ticks={} work={} pos={},{} cane={},{} energy={} magic={} gifts={} points={}",now-first,var(0),now-start,var(2),var(3),var(9),var(10),var(4),var(5),var(7),var(6)+65536*var(24));}
                if n==1 {travel=0; last_fuel=0; last_frac=0;}
                let v=velocity(n);
                travel+=v;
                let distance=travel/2400;
                assert_eq!(var(21),travel%2400);
                assert_eq!(var(19),distance.saturating_sub(19)/38);
                let rate=2600+n/2+n*n/4096+n.saturating_sub(2700).pow(2)/192;
                last_frac=(last_frac+rate.min(v*5/2))%16384;
                last_fuel=(last_fuel+rate.min(v*3/2))%16384;
                min_energy=min_energy.min(var(4));
                min_magic=min_magic.min(var(5));
                assert_eq!(var(23),last_fuel);
                if full {assert!(var(7)+1>=var(19));}
                if var(4)>0 {assert_eq!(var(22),last_frac);}
                if var(4)==0 || var(5)==0 {
                    println!("loss frame={} passed={} hits={} score={} activeCycles={}",n,var(19),var(7),var(6),now-first);
                }
                previous=var(7);
                if retried==1 && n==2 {
                    println!("retry energy={} magic={} hits={} score={} best={}",var(4),var(5),var(7),var(6),var(20));
                    machine.key_press(MartyKey::Escape,Default::default());
                }
                if [1,30,120,1200,2400,3000,3600,3800,8000,12000,15500].contains(&n) {screen(&machine,n);}
            }
            else if pc==ptr(17) {
                println!("route={} minEnergy={} minMagic={} score={}",var(19),min_energy,min_magic,var(6)+65536*var(24));
                println!("end frame={} gifts={} energy={} magic={} mean={} peak={} elapsed={} ticks={}",var(1),var(7),var(4),var(5),sum/var(1) as u64,peak,now-first,var(0));
                if full {assert_eq!(var(19),1000);assert_eq!(var(7),if mode=="perfect"{1000}else{999});} done=now;
            }
            if done!=0 && now-done>350000 {
                screen(&machine,9999);

                if mode=="pause" && retried==0 {
                    machine.key_press(MartyKey::Enter,Default::default());
                    entered=now;
                    retried=1;
                } else { machine.key_press(MartyKey::Escape,Default::default()); }
                done=0;
            }
            if machine.bus().peek_u8(ip).unwrap()==0xcd && machine.bus().peek_u8(ip+1).unwrap()==0x21 && machine.cpu().get_register8(Register8::AH)==0x4c {
                println!("exit DOS, BIOS mode {}",machine.bus().peek_u8(0x449).unwrap());
                return
            }
        }
        machine.run(1,&mut control);
    }
    panic!("timeout");
}
