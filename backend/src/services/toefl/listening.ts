import type { Section } from './types.js'

// 토플 듣기. 대본과 문제는 모두 새로 쓴 것이다 (docs/specs/spec_toefl.md)
export const listening: Section = {
    key: 'listening',
    title: '듣기',
    tasks: [
        {
            key: 'response',
            title: '알맞은 대답',
            tip: '첫 낱말(Who, When, Why, Would, Did ...)을 놓치지 마세요. 정답이 늘 곧이곧대로 답하지는 않습니다. "모르겠다", "이미 했다"처럼 **돌려 말하는 대답**이 자주 맞습니다. 들린 낱말을 그대로 되풀이하는 보기는 함정일 때가 많습니다.',
            items: [
                {
                    key: 'l-resp-1', title: '한마디 대화 1', kind: 'questions',
                    questions: [
                        { say: 'Do you know when the library closes tonight?', q: 'Choose the best response.', choices: ['I think it\'s open until ten.', 'It\'s next to the science building.', 'Yes, I returned all of them last night.', 'No, it isn\'t very close.'], why: '`when` 을 물었으니 시각이 답입니다. closes 와 소리가 비슷한 close(가까운)는 함정입니다.' },
                        { say: 'Would you mind if I sat here?', q: 'Choose the best response.', choices: ['Not at all. Go right ahead.', 'Yes, I sat over there yesterday.', 'I don\'t mind walking.', 'Sure, I\'ll be there at six.'], why: '`Would you mind` 는 "싫으세요?"라는 뜻이라, 앉아도 좋다면 `Not at all` 로 답합니다.' },
                        { say: 'How did your presentation go this morning?', q: 'Choose the best response.', choices: ['Better than I expected, actually.', 'I went there by bus.', 'It\'s mostly about marine biology.', 'I\'ll present it to you now.'], why: '`How did ... go` 는 어떻게 되었는지를 묻습니다. go 를 "가다"로 들으면 버스 답을 고르게 됩니다.' },
                        { say: 'You haven\'t seen my blue notebook, have you?', q: 'Choose the best response.', choices: ['Did you check under your desk?', 'Yes, blue is my favorite color.', 'I haven\'t read that book.', 'No, I took notes in class.'], why: '되묻는 말로 도와주는 대답입니다. 찾는 물건을 보았는지 물었지 색이나 책 내용을 묻지 않았습니다.' },
                        { say: 'Why don\'t we ask Professor Kim for an extension?', q: 'Choose the best response.', choices: ['It\'s worth a try, I suppose.', 'Because she teaches on Mondays.', 'Her extension is four-two-one.', 'We didn\'t ask her anything.'], why: '`Why don\'t we` 는 까닭을 묻는 말이 아니라 "~하자"는 제안입니다. extension 은 여기서 기한 연장이고, 내선 번호는 함정입니다.' },
                        { say: 'Aren\'t you coming to the game with us?', q: 'Choose the best response.', choices: ['I wish I could, but I have to work.', 'It was a very exciting game to watch.', 'Yes, they came with us.', 'The other team is coming too.'], why: '함께 가지 않느냐는 물음에 못 간다고 까닭을 댑니다. `I wish I could` 는 정중히 거절하는 말입니다.' },
                        { say: 'Who\'s in charge of ordering the lab supplies?', q: 'Choose the best response.', choices: ['That would be Daniel, I believe.', 'There\'s no extra charge for students.', 'They should arrive on Friday.', 'In the cabinet by the door.'], why: '`Who` 를 물었으니 사람입니다. `in charge of` 는 "맡은"이고, 요금(charge)과 다릅니다.' },
                        { say: 'I thought the assignment was due next week.', q: 'Choose the best response.', choices: ['So did I, until I checked the website.', 'Yes, I\'ll be away next week.', 'It was assigned to our group.', 'No, I thought about it very carefully.'], why: '`I thought ...` 는 "~인 줄 알았는데 아니더라"는 말입니다. 나도 그런 줄 알았다가 맞장구가 됩니다.' },
                        { say: 'Should we take the train or drive to the conference?', q: 'Choose the best response.', choices: ['Parking there is a nightmare.', 'Yes, that sounds good to me.', 'The conference lasts for two days.', 'I trained for several weeks.'], why: '주차가 끔찍하다는 말은 기차를 타자는 뜻입니다. 둘 중 하나를 고르라는 물음에 `Yes` 로 답할 수 없습니다.' },
                        { say: 'Can you give me a hand with these boxes?', q: 'Choose the best response.', choices: ['Just let me finish this email.', 'I gave them to you earlier.', 'My hands are quite cold this morning.', 'There are six of them in all.'], why: '이메일만 마치고 돕겠다는 뜻입니다. `give a hand` 는 "도와주다"이고, `Can you give me a hand` 는 도와 달라는 부탁입니다.' },
                    ],
                },
                {
                    key: 'l-resp-2', title: '한마디 대화 2', kind: 'questions',
                    questions: [
                        { say: 'Have you decided which courses you\'re taking next term?', q: 'Choose the best response.', choices: ['I\'m still waiting to talk to my advisor.', 'Yes, the course was extremely difficult.', 'It takes about three months.', 'The term ended last Friday.'], why: '아직 정하지 못했다고 돌려 말합니다. 지난 학기나 걸리는 시간은 묻지 않았습니다.' },
                        { say: 'This coffee machine is broken again.', q: 'Choose the best response.', choices: ['Maybe it\'s time to get a new one.', 'I take mine without sugar.', 'Yes, I had a short break around noon.', 'It makes excellent coffee.'], why: '`again` 에는 지겹다는 마음이 담겨 있습니다. 새로 사자는 말이 자연스럽게 이어집니다.' },
                        { say: 'How long have you been studying Spanish?', q: 'Choose the best response.', choices: ['Since I was in high school.', 'About three times a week.', 'It\'s a two-hour class in the evening.', 'I\'d like to study in Spain.'], why: '`How long have you been` 은 언제부터 이어졌는지 묻습니다. 일주일에 몇 번은 `How often` 의 답입니다.' },
                        { say: 'Didn\'t you say the meeting was in room twelve?', q: 'Choose the best response.', choices: ['They moved it to the main hall.', 'Yes, there were twelve people there.', 'I said I would meet him.', 'It starts at a quarter past.'], why: '내가 그렇게 말하지 않았느냐는 물음에, 장소가 바뀌었다고 알려 줍니다.' },
                        { say: 'Could you turn the music down a little?', q: 'Choose the best response.', choices: ['Oh, sorry. I didn\'t realize it was so loud.', 'I turned left at the corner.', 'Yes, I like this song too.', 'She turned down the offer.'], why: '`turn down` 은 소리를 줄이다입니다. 제안을 거절하다라는 다른 뜻이 함정으로 나왔습니다.' },
                        { say: 'What\'s the new roommate like?', q: 'Choose the best response.', choices: ['Pretty quiet, but friendly.', 'He\'d like the bigger room.', 'I\'d like that very much.', 'He moved in on Sunday.'], why: '`What is ... like?` 는 어떤 사람인지 묻습니다. `like` 를 "좋아하다"나 "원하다"로 들으면 안 됩니다.' },
                        { say: 'I can\'t believe the tickets are already sold out.', q: 'Choose the best response.', choices: ['We should have bought them sooner.', 'I believe they\'re ten dollars.', 'Yes, I sold my old bicycle.', 'The show was better than I thought.'], why: '`should have bought` 는 하지 않은 일을 아쉬워하는 말입니다.' },
                        { say: 'Is anyone using this chair?', q: 'Choose the best response.', choices: ['My friend is just getting a drink.', 'Yes, it\'s much more comfortable now.', 'He\'s the chair of the department.', 'You can use my pen if you like.'], why: '친구 자리라는 뜻을 돌려 말합니다. 학과장(chair)은 소리만 같은 함정입니다.' },
                        { say: 'When are you planning to hand in your report?', q: 'Choose the best response.', choices: ['As soon as I fix the last chart.', 'It\'s about water pollution.', 'I handed him the keys.', 'To Professor Allen\'s office.'], why: '`When` 에 `As soon as ...`(~하자마자)로 답했습니다. 시각을 숫자로 말하지 않아도 때를 말한 것입니다.' },
                        { say: 'You look like you could use a break.', q: 'Choose the best response.', choices: ['I\'ve been at this since six.', 'I didn\'t break anything.', 'No, I don\'t know how to use it.', 'I\'ll look for it right away.'], why: '`could use` 는 "있으면 좋겠다"입니다. 여섯 시부터 붙잡고 있었다는 말은 그렇다는 대답입니다.' },
                    ],
                },
                {
                    key: 'l-resp-3', title: '한마디 대화 3', kind: 'questions',
                    questions: [
                        { say: 'If it rains, are we still going on the field trip?', q: 'Choose the best response.', choices: ['The professor said to bring a coat.', 'It rained a lot last April.', 'Yes, the field was very muddy that day.', 'We went to the art museum.'], why: '겉옷을 가져오라고 했으니 비가 와도 간다는 뜻입니다. 지난 일을 말하는 보기는 앞으로의 일을 물은 것과 맞지 않습니다.' },
                        { say: 'I heard you got the internship.', q: 'Choose the best response.', choices: ['Word travels fast around here.', 'I heard it on the radio.', 'It ships in about a week.', 'You should turn in the form by Friday.'], why: '소문이 참 빠르다는 말로 그렇다고 인정합니다. `internship` 에서 ship 만 들으면 배송 보기를 고르게 됩니다.' },
                        { say: 'Where can I get this form signed?', q: 'Choose the best response.', choices: ['Try the registrar\'s office downstairs.', 'Sign it before the end of May.', 'It\'s a two-page form.', 'I saw the sign on the front door.'], why: '`Where` 를 물었습니다. 언제까지 서명하는지는 다른 물음의 답입니다.' },
                        { say: 'You\'re not going to finish all of that, are you?', q: 'Choose the best response.', choices: ['Help yourself. I\'m already full.', 'I finished it in the library.', 'Yes, we\'re all going together.', 'It ends at half past nine.'], why: '다 먹지 않을 거면 좀 달라는 뜻입니다. `Help yourself` 는 마음껏 드세요입니다.' },
                        { say: 'What made you switch majors?', q: 'Choose the best response.', choices: ['One really good economics class.', 'I made it myself last weekend.', 'The switch is behind the door.', 'I\'m switching to a new phone.'], why: '`What made you ...` 는 무엇 때문에 그랬는지 묻습니다. 좋은 수업 하나 때문이라는 답입니다.' },
                        { say: 'We\'re almost out of printer paper.', q: 'Choose the best response.', choices: ['I\'ll put in an order this afternoon.', 'My paper is almost ten pages.', 'I went out for a few minutes.', 'The printer is on the second floor.'], why: '`out of` 는 다 떨어졌다는 뜻입니다. 주문하겠다는 말이 문제를 풀어 줍니다.' },
                        { say: 'Did the professor go over the exam format?', q: 'Choose the best response.', choices: ['Only briefly, at the very end.', 'She went over there by herself.', 'The exam is over at noon.', 'I did better than last time.'], why: '`go over` 는 훑어 설명하다입니다. 끝에 짧게 했다고 답합니다.' },
                        { say: 'How come you weren\'t at practice yesterday?', q: 'Choose the best response.', choices: ['I had a dentist appointment.', 'I usually come by subway.', 'Practice starts at five.', 'I\'ll come if I have time.'], why: '`How come` 은 `Why` 와 같습니다. 오는 방법(`How`)을 물은 것이 아닙니다.' },
                        { say: 'Do you want to grab lunch before the seminar?', q: 'Choose the best response.', choices: ['Let me see if I can move my one o\'clock.', 'The seminar was quite interesting.', 'I grabbed the wrong jacket.', 'Lunch cost me twelve dollars.'], why: '1시 약속을 옮길 수 있는지 보겠다, 곧 가고 싶다는 뜻입니다. `my one o\'clock` 은 1시에 있는 약속입니다.' },
                        { say: 'That was the last bus, wasn\'t it?', q: 'Choose the best response.', choices: ['I\'m afraid we\'ll have to walk.', 'It lasted almost an hour.', 'Yes, I took the bus last week.', 'The bus stop is on the left.'], why: '걸어가야겠다는 말은 그렇다는 뜻입니다. last 가 "마지막", "이어지다", "지난"으로 다르게 쓰였습니다.' },
                    ],
                },
                {
                    key: 'l-resp-4', title: '한마디 대화 4', kind: 'questions',
                    questions: [
                        { say: 'Where did you end up parking this morning?', q: 'Choose the best response.', choices: ['My sister dropped me off.', 'The park opens at eight.', 'It ended around noon, I think.', 'Yes, I found it quite easily.'], why: '차를 댈 일이 없었다고 돌려 답합니다. `end up -ing` 는 "결국 ~하게 되다"이고, 끝났다(ended)와 공원(park)은 소리만 닮았습니다.' },
                        { say: 'Do you want me to proofread your essay?', q: 'Choose the best response.', choices: ['Only if you have time.', 'I read it in the newspaper.', 'Yes, you wrote it very well.', 'The essay has five pages.'], why: '`Only if you have time` 는 부담 주지 않으면서 부탁을 받아들이는 말입니다.' },
                        { say: 'Why is the cafeteria so empty today?', q: 'Choose the best response.', choices: ['Most people have already gone home for the break.', 'I\'d rather have a sandwich and a bottle of water.', 'It\'s on the ground floor, across from the bookstore.', 'The cups are empty, so let\'s ask for some more.'], why: '`Why` 의 답은 까닭입니다. 모두 방학이라 집에 갔다는 말이 사람이 없는 것을 설명합니다.' },
                        { say: 'I\'m afraid the professor\'s office hours are over.', q: 'Choose the best response.', choices: ['Then I\'ll try again on Thursday.', 'Don\'t be scared. She\'s very kind.', 'It takes over an hour to get there.', 'Her office is bigger than I thought.'], why: '`I\'m afraid` 는 무섭다가 아니라 "유감이지만"입니다. 그럼 목요일에 다시 오겠다는 말이 맞습니다.' },
                        { say: 'How often does the shuttle run on weekends?', q: 'Choose the best response.', choices: ['There isn\'t one on Sundays.', 'I usually run in the morning.', 'It costs two dollars each way.', 'The driver was very friendly.'], why: '횟수를 물었지만 일요일에는 아예 없다고 알려 줍니다. run 은 "운행하다"입니다.' },
                        { say: 'You\'re not still working on that lab report, are you?', q: 'Choose the best response.', choices: ['Unfortunately, I had to start over.', 'Yes, the lab is still open until nine.', 'No, I don\'t work there anymore.', 'The report said it might rain.'], why: '처음부터 다시 해야 했다는 말은 아직 하고 있다는 뜻입니다. 일터나 날씨 보도는 낱말만 겹칩니다.' },
                        { say: 'Could I borrow your notes from Tuesday\'s class?', q: 'Choose the best response.', choices: ['I was going to ask you the same thing.', 'I noticed that the classroom was cold.', 'You can return the book next Tuesday.', 'The class meets twice a week, I think.'], why: '나도 부탁하려던 참이라는 말은 나에게도 없다는 뜻입니다. 되묻지도 거절하지도 않고 사정을 알려 줍니다.' },
                        { say: 'Which of these two posters do you think looks better?', q: 'Choose the best response.', choices: ['The one with fewer words.', 'Yes, I think they do.', 'I posted it yesterday.', 'You look better today.'], why: '`Which` 는 고르라는 말입니다. `Yes` 로 답할 수 없고, post 와 look better 는 낱말만 되풀이했습니다.' },
                        { say: 'It turns out the exam covers chapter nine after all.', q: 'Choose the best response.', choices: ['There goes my weekend.', 'I\'ve turned it off already.', 'The cover is a bit torn.', 'After all of them, please.'], why: '`There goes my weekend` 는 주말이 날아갔다는 푸념입니다. 공부할 것이 늘었으니 자연스럽습니다.' },
                        { say: 'Have you heard back from the internship program?', q: 'Choose the best response.', choices: ['They said to expect an answer by Friday.', 'My back has been hurting since Monday.', 'I heard that song on the radio as well.', 'Yes, I\'ll be back in twenty minutes.'], why: '`hear back` 은 답을 듣다입니다. 금요일까지 기다리라고 했으니 아직 못 들었다는 뜻입니다.' },
                    ],
                },
                {
                    key: 'l-resp-5', title: '한마디 대화 5', kind: 'questions',
                    questions: [
                        { say: 'Shouldn\'t we have turned left at that corner?', q: 'Choose the best response.', choices: ['You\'re right. Let\'s go back.', 'It\'s your turn to drive.', 'There\'s nothing left to eat.', 'No, I don\'t have a quarter.'], why: '`Shouldn\'t we have p.p.` 는 "~했어야 하지 않나"입니다. 길을 지나쳤으니 돌아가자는 답이 이어집니다.' },
                        { say: 'What\'s keeping you from joining the choir?', q: 'Choose the best response.', choices: ['Have you ever heard me sing?', 'You can keep it if you want.', 'They meet in the chapel.', 'I joined them for dinner.'], why: '`What\'s keeping you from ...` 은 왜 안 하느냐는 물음입니다. 내 노래를 들어 봤느냐는 되물음은 노래를 못한다는 농담입니다.' },
                        { say: 'I don\'t suppose you have a spare charger.', q: 'Choose the best response.', choices: ['What kind of phone is it?', 'There\'s no charge for that.', 'I suppose it was too heavy.', 'In my spare time, I paint.'], why: '`I don\'t suppose you have ...` 는 조심스러운 부탁입니다. 전화기 종류를 되물어 도와주려 합니다.' },
                        { say: 'When did they start locking the side entrance?', q: 'Choose the best response.', choices: ['Right after the bikes were stolen.', 'Just past the main entrance.', 'I\'ve been looking for it, too.', 'With a key from the front desk.'], why: '`When` 을 자전거 도난 직후라는 사건으로 답합니다. locking 과 looking 을 가려 들으세요.' },
                        { say: 'Are you going to the department dinner or not?', q: 'Choose the best response.', choices: ['It depends on who else is going.', 'The food there was a little salty.', 'No, I\'m not in that department store.', 'Yes, I usually have dinner at seven.'], why: '아직 정하지 않았다는 답입니다. `It depends on ...` 은 말하기에서도 쓸모가 많습니다.' },
                        { say: 'Professor Lin\'s lectures are hard to follow, aren\'t they?', q: 'Choose the best response.', choices: ['Sitting closer to the front helps.', 'I followed them to the station.', 'They\'re not as hard as the floor.', 'She lectures at ten and at two.'], why: '`hard to follow` 는 알아듣기 어렵다입니다. 앞자리에 앉으면 낫다는 말은 공감하면서 도움을 주는 답입니다.' },
                        { say: 'Would you rather meet before class or after?', q: 'Choose the best response.', choices: ['I have to leave as soon as it ends.', 'Yes, that would be much better.', 'I\'ve met most of them before.', 'The class is larger than last year.'], why: '끝나자마자 가야 한다는 말은 수업 전에 만나자는 뜻입니다. 고르라는 물음이라 `Yes` 는 답이 되지 않습니다.' },
                        { say: 'The projector won\'t turn on, and I present in five minutes.', q: 'Choose the best response.', choices: ['Is it plugged in?', 'What a lovely present!', 'It\'s a great project.', 'Turn right at the stairs.'], why: '급한 사정을 듣고 전원부터 묻습니다. present 는 여기서 "발표하다"이고 선물이 아닙니다.' },
                        { say: 'How come you didn\'t apply for the scholarship?', q: 'Choose the best response.', choices: ['I missed the deadline by a day.', 'I came with two of my classmates.', 'By filling out the form online.', 'It was a very generous amount.'], why: '`How come` 은 Why 입니다. How 로만 들으면 신청하는 방법을 고르게 됩니다.' },
                        { say: 'Mind if I open a window?', q: 'Choose the best response.', choices: ['Please do. It\'s stuffy in here.', 'Yes, I\'ve changed my mind.', 'The store opens at nine-thirty.', 'I can see the lake from my window.'], why: '`(Do you) mind if ...` 에 `Please do` 는 그렇게 하라는 허락입니다. stuffy 는 공기가 답답하다는 말입니다.' },
                    ],
                },
                {
                    key: 'l-resp-6', title: '한마디 대화 6', kind: 'questions',
                    questions: [
                        { say: 'Do you happen to know whose umbrella this is?', q: 'Choose the best response.', choices: ['It\'s been there since last week.', 'It happened right after lunch.', 'It\'s supposed to rain tonight.', 'Who\'s coming with us?'], why: '누구 것인지는 모르지만 지난주부터 있었다고 아는 만큼 답합니다. whose 와 who\'s 는 소리가 같습니다.' },
                        { say: 'We could split the cost of the textbook.', q: 'Choose the best response.', choices: ['That works for me.', 'I spilled some on it.', 'It cost me an hour.', 'The text is too small.'], why: '`We could ...` 는 제안이고, `That works for me` 는 좋다는 답입니다. split(나누다)과 spill(쏟다)을 가려 들으세요.' },
                        { say: 'Why did Maria drop the photography class?', q: 'Choose the best response.', choices: ['You\'d have to ask her.', 'She picked it up again.', 'Because it\'s a nice photo.', 'It\'s a very small class.'], why: '나는 모른다는 말을 `You\'d have to ask her` 로 돌려 합니다. Because 로 시작해도 내용이 맞지 않으면 답이 아닙니다.' },
                        { say: 'I\'ve never seen the library this crowded.', q: 'Choose the best response.', choices: ['It\'s finals week, remember?', 'I saw it there on the shelf.', 'The clouds are moving in.', 'I\'ve never read that one.'], why: '기말시험 주간이라 그렇다고 까닭을 알려 줍니다. crowded 와 clouds 의 소리에 속지 마세요.' },
                        { say: 'Can we still get a refund for the concert?', q: 'Choose the best response.', choices: ['Not unless it\'s canceled.', 'I found it at the concert.', 'It was still very loud.', 'Yes, we got great seats.'], why: '`Not unless it\'s canceled` 는 취소되지 않는 한 안 된다는 말입니다. 부정이 두 번 겹칠 때 천천히 푸세요.' },
                        { say: 'How did you manage to finish so early?', q: 'Choose the best response.', choices: ['I got started over the break.', 'The manager left at six.', 'I\'ll finish it this evening.', 'It was earlier than usual.'], why: '`How did you manage to` 는 어떻게 해냈는지를 묻습니다. 방학 때 미리 시작했다는 것이 비결입니다.' },
                        { say: 'Should I save you a seat, or are you running late?', q: 'Choose the best response.', choices: ['I\'ll be there in two minutes.', 'I run three times a week.', 'It\'s safe to sit there.', 'Yes, it was too late.'], why: '곧 도착한다고 답해, 많이 늦지는 않는다고 알려 줍니다. `running late` 는 늦는 중이라는 말이고 달리기가 아닙니다.' },
                        { say: 'Didn\'t they say the results would be posted by noon?', q: 'Choose the best response.', choices: ['You know how these things go.', 'The post office closes at noon.', 'I\'ll post the letter for you.', 'Yes, I had lunch with them.'], why: '원래 이런 일은 늦어지기 마련이라는 체념입니다. 결과가 아직 안 나왔다는 사정을 함께 읽어야 합니다.' },
                        { say: 'Who should I talk to about changing my dorm room?', q: 'Choose the best response.', choices: ['Start with your floor advisor.', 'It has a better view of the park.', 'Yes, you should change the sheets.', 'We talked for more than an hour.'], why: '`Who` 를 물었으니 사람입니다. `Start with ...` 는 먼저 그 사람에게 가 보라는 말입니다.' },
                        { say: 'That documentary was longer than it needed to be.', q: 'Choose the best response.', choices: ['I nearly fell asleep in the middle.', 'Yes, I need it by tomorrow.', 'I don\'t have the documents.', 'It won\'t be very long now.'], why: '쓸데없이 길었다는 불평에, 중간에 잠들 뻔했다고 맞장구칩니다.' },
                    ],
                },
            ],
        },
        {
            key: 'conversation',
            title: '대화',
            tip: '처음 두 마디에서 **무슨 문제인지**, 마지막 두 마디에서 **무엇을 하기로 했는지** 잡으세요. `Actually`, `but`, `Oh` 뒤에서 이야기가 바뀝니다.',
            items: [
                {
                    key: 'l-conv-1', title: '교재 사기', kind: 'questions', scene: '두 학생이 서점 앞에서 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Are you buying the chemistry textbook? It\'s ninety dollars.' },
                        { who: 'B', text: 'I was about to, but then I found out the library keeps two copies on reserve.' },
                        { who: 'A', text: 'On reserve? So you can\'t take them home?' },
                        { who: 'B', text: 'Right, two hours at a time. But I live five minutes from the library, so that\'s fine for me.' },
                        { who: 'A', text: 'I have a forty-minute commute. I don\'t think that would work.' },
                        { who: 'B', text: 'Then look for last year\'s edition. Professor Lin said the chapters are the same. Only the problem numbers changed.' },
                        { who: 'A', text: 'Oh, that\'s good to know. I\'ll check the used section first, then.' },
                    ],
                    questions: [
                        { q: 'Why would the library copy not suit the first speaker?', choices: ['The library is far from the speaker\'s home', 'The copy there is last year\'s edition', 'The library charges students a daily fee', 'The library closes before classes end'], why: '40분 걸려 다니는데 책은 두 시간씩 도서관 안에서만 볼 수 있습니다. 옛 판 이야기는 도서관 책이 아니라 중고 책에 관한 것입니다.' },
                        { q: 'What will the student probably do next?', choices: ['Look for a used copy of the older edition', 'Ask Professor Lin to change the problems', 'Borrow the textbook for a two-hour period', 'Buy the new textbook for ninety dollars'], why: '마지막 말 `I\'ll check the used section first` 와 바로 앞의 작년 판 이야기를 합치면 됩니다.' },
                    ],
                },
                {
                    key: 'l-conv-2', title: '조별 과제', kind: 'questions', scene: '같은 조의 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'I looked at the slides last night. There are thirty-two of them.' },
                        { who: 'B', text: 'I know. Everybody added their own section and nobody took anything out.' },
                        { who: 'A', text: 'We only have ten minutes. We\'d have to talk like auctioneers.' },
                        { who: 'B', text: 'What if we cut the history part? The professor covered most of it in class anyway.' },
                        { who: 'A', text: 'That was Kevin\'s section. He worked pretty hard on it.' },
                        { who: 'B', text: 'True. Maybe we could move it to the handout, so it isn\'t wasted.' },
                        { who: 'A', text: 'I like that. Let me message him before we change anything.' },
                    ],
                    questions: [
                        { q: 'What does the speaker mean by "We\'d have to talk like auctioneers"?', choices: ['They would need to speak extremely fast', 'They would need to sell their ideas well', 'They would need to speak in a loud voice', 'They would need to practice many times'], why: '10분에 32장이라는 말 바로 뒤입니다. 경매사는 말이 아주 빠른 것으로 알려져 있습니다. 표현을 몰라도 앞 문장으로 짐작할 수 있습니다.' },
                        { q: 'What do the speakers agree to do first?', choices: ['Contact Kevin about their idea', 'Delete the slides about history', 'Ask the professor for more time', 'Print the handout for the class'], why: '`Let me message him before we change anything` 에서 before 가 차례를 알려 줍니다. 지우거나 옮기는 것은 그다음입니다.' },
                    ],
                },
                {
                    key: 'l-conv-3', title: '기숙사 난방', kind: 'questions', scene: '학생이 기숙사 사무실에 들렀습니다.',
                    audio: [
                        { who: 'A', text: 'Hi, I reported a broken heater on Monday, and it still isn\'t working.' },
                        { who: 'B', text: 'Let me look. Room two-fifteen? It says here that a technician came by on Tuesday, but no one answered.' },
                        { who: 'A', text: 'I was in class all day. I didn\'t get any message about it.' },
                        { who: 'B', text: 'They usually leave a card under the door. Anyway, if you sign this form, they can go in without you.' },
                        { who: 'A', text: 'That\'s fine with me. How soon could they come?' },
                        { who: 'B', text: 'Tomorrow morning at the latest. In the meantime, I can lend you a small electric heater.' },
                        { who: 'A', text: 'That would be a lifesaver. It was freezing in there last night.' },
                    ],
                    questions: [
                        { q: 'Why was the heater not repaired on Tuesday?', choices: ['The student was not in the room', 'The technician went to the wrong room', 'The office lost the student\'s report', 'The technician was missing a part'], why: '기사가 왔지만 아무도 대답하지 않았고, 학생은 온종일 수업에 있었습니다.' },
                        { q: 'What does signing the form allow?', choices: ['Workers to enter while the student is away', 'The student to move to a different room', 'The student to keep the electric heater', 'Workers to leave a card under the door'], why: '`they can go in without you` 를 다르게 쓴 것입니다. 전기난로는 서류와 상관없이 빌려줍니다.' },
                    ],
                },
                {
                    key: 'l-conv-4', title: '지도 교수 면담', kind: 'questions', scene: '학생이 교수의 연구실을 찾았습니다.',
                    audio: [
                        { who: 'A', text: 'Professor, do you have a minute? I\'m stuck on my topic. I want to write about advertising.' },
                        { who: 'B', text: 'That\'s a wonderful subject for a book. You have eight pages.' },
                        { who: 'A', text: 'So, too broad.' },
                        { who: 'B', text: 'A little. Is there one advertisement you keep thinking about?' },
                        { who: 'A', text: 'Actually, yes. There\'s a cereal box from the nineteen fifties that my grandmother kept.' },
                        { who: 'B', text: 'Now that I would like to read about. What does it promise? Who is in the picture, and who isn\'t?' },
                        { who: 'A', text: 'I could compare it with a box from today.' },
                        { who: 'B', text: 'Good. Bring me one paragraph on that by Thursday, and we\'ll see if it holds up.' },
                    ],
                    questions: [
                        { q: 'What does the professor imply by saying "That\'s a wonderful subject for a book"?', choices: ['The topic is too large for the assignment', 'The student should become a professional writer', 'The professor has written a book on the topic', 'The topic has already been studied too often'], why: '칭찬처럼 들리지만 뒤에 `You have eight pages` 가 붙습니다. 학생도 `too broad` 라고 알아듣습니다.' },
                        { q: 'What does the professor ask the student to bring?', choices: ['A paragraph comparing two cereal boxes', 'A cereal box that belonged to a relative', 'An eight-page paper about advertising', 'A list of advertisements from the 1950s'], why: '`one paragraph on that` 에서 that 은 바로 앞의 옛 상자와 오늘 상자의 비교입니다.' },
                    ],
                },
                {
                    key: 'l-conv-5', title: '일정 바꾸기', kind: 'questions', scene: '카페에서 일하는 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Any chance you could take my Saturday shift? My sister\'s in town.' },
                        { who: 'B', text: 'This Saturday? I would, but I already said yes to Maria for the morning.' },
                        { who: 'A', text: 'Mine\'s in the evening, actually. Five to nine.' },
                        { who: 'B', text: 'Oh. Then I\'d be here practically all day. Could we split it? I\'ll do five to seven.' },
                        { who: 'A', text: 'That would still help a lot. Our dinner is at seven thirty, so I just need to find someone for the rest.' },
                        { who: 'B', text: 'Try Jonas. He was complaining that he didn\'t get enough hours this month.' },
                    ],
                    questions: [
                        { q: 'What does the second speaker offer to do?', choices: ['Work half of the evening shift', 'Trade shifts with Maria instead', 'Work both shifts on Saturday', 'Ask the manager to close early'], why: '5시부터 9시까지 가운데 5시부터 7시까지, 곧 절반을 맡겠다고 했습니다(`split it`).' },
                        { q: 'Why is Jonas mentioned?', choices: ['He would probably like to work more', 'He often complains about his shifts', 'He is having dinner with the sister', 'He is in charge of the work schedule'], why: '근무 시간이 모자라다고 불평했으니 남은 두 시간을 반길 것이라는 뜻입니다. 불평이라는 낱말만 듣고 고르면 틀립니다.' },
                    ],
                },
                {
                    key: 'l-conv-6', title: '잃어버린 파일', kind: 'questions', scene: '두 학생이 컴퓨터실에서 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Please tell me you know how to get back a deleted file.' },
                        { who: 'B', text: 'Depends. Was it on your laptop or on one of these machines?' },
                        { who: 'A', text: 'This one. I saved it to the desktop yesterday, and today it\'s gone.' },
                        { who: 'B', text: 'Ah. The lab computers erase everything overnight. There\'s a sign about it, but it\'s behind the printer.' },
                        { who: 'A', text: 'Very helpful. That was six pages.' },
                        { who: 'B', text: 'Did you email a draft to anyone? Or print one?' },
                        { who: 'A', text: 'Wait. I sent it to my roommate to proofread. She has everything but the conclusion.' },
                        { who: 'B', text: 'There you go. And next time, save it online.' },
                    ],
                    questions: [
                        { q: 'What does the student mean by saying "Very helpful"?', choices: ['The sign is in a useless place', 'The advice solved the problem', 'The printer has been repaired', 'The sign explained the rule well'], why: '안내문이 프린터 뒤에 있다는 말에 비꼬는 것입니다. 말의 겉뜻과 속뜻이 반대입니다.' },
                        { q: 'What will the student still have to do?', choices: ['Write the ending of the paper again', 'Rewrite all six pages from memory', 'Print a new copy for the roommate', 'Ask the lab staff to recover the file'], why: '`everything but the conclusion` 은 결론만 빼고 모두라는 뜻입니다. 여기서 but 은 except 입니다.' },
                    ],
                },
                {
                    key: 'l-conv-7', title: '도서관 연체료', kind: 'questions', scene: '학생이 도서관 직원과 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Hi. I got an email saying I owe eighteen dollars for a book I returned two weeks ago.' },
                        { who: 'B', text: 'Let me look. It says here the book is still checked out. Where did you leave it?' },
                        { who: 'A', text: 'In the return box outside the science library.' },
                        { who: 'B', text: 'Ah. That box belongs to the city library, not to us. They share the building, but not the system.' },
                        { who: 'A', text: 'So it\'s been sitting in the wrong place this whole time?' },
                        { who: 'B', text: 'Most likely. I can call over there and have them pull it off their cart. Once they confirm the date you dropped it off, I can cancel the fee.' },
                        { who: 'A', text: 'That would be great. Do I need to come back?' },
                        { who: 'B', text: 'No, just keep an eye on your email.' },
                    ],
                    questions: [
                        { q: 'What caused the problem?', choices: ['The book was returned to a different library', 'The book was returned two weeks too late', 'The student gave the wrong email address', 'The return box was locked for the weekend'], why: '건물은 함께 쓰지만 시스템이 다른 도서관의 반납함에 넣었습니다.' },
                        { q: 'What must happen before the fee is canceled?', choices: ['The date of the return has to be confirmed', 'The student has to bring the book back', 'The student has to pay half of the amount', 'The two libraries have to share a system'], why: '`Once they confirm the date you dropped it off` 가 조건입니다. once 는 "~하고 나면"입니다.' },
                    ],
                },
                {
                    key: 'l-conv-8', title: '룸메이트와 청소', kind: 'questions', scene: '함께 사는 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'I made a cleaning chart. Everyone gets one job a week.' },
                        { who: 'B', text: 'Another chart? We had one in the fall. It lasted about nine days.' },
                        { who: 'A', text: 'That one was too complicated. This one fits on a sticky note.' },
                        { who: 'B', text: 'Honestly, I don\'t think the chart is the issue. I\'m happy to clean. I just never know when people are coming over, so I do it the day after, when it\'s too late.' },
                        { who: 'A', text: 'So you\'d do it if you knew in advance?' },
                        { who: 'B', text: 'Sure. Just send a message the night before.' },
                        { who: 'A', text: 'Fine. But I\'m putting the note on the fridge anyway.' },
                    ],
                    questions: [
                        { q: 'Why does the second speaker mention nine days?', choices: ['To suggest that charts do not work for long', 'To ask for more time to finish the cleaning', 'To explain how often the kitchen is cleaned', 'To praise the chart they used in the fall'], why: '가을에 만든 표가 아흐레밖에 못 갔다며 이번에도 미덥지 않다고 말하는 것입니다.' },
                        { q: 'What does the second speaker ask for?', choices: ['Notice before guests arrive', 'A simpler chart on the fridge', 'A different job every week', 'Help with cleaning the day after'], why: '`Just send a message the night before`. 누가 오는지 미리 알면 치우겠다고 했습니다.' },
                    ],
                },
                {
                    key: 'l-conv-9', title: '수강 신청', kind: 'questions', scene: '학생이 학적과 직원과 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'I\'m trying to register for Statistics Two, but the system keeps blocking me.' },
                        { who: 'B', text: 'It looks like you\'re missing the first course.' },
                        { who: 'A', text: 'I took it at my old college, though. I transferred in January.' },
                        { who: 'B', text: 'Then the credit probably hasn\'t been entered yet. That usually takes a month or so.' },
                        { who: 'A', text: 'Registration closes on Friday.' },
                        { who: 'B', text: 'Right. In that case, don\'t wait for us. Email the professor your old transcript and ask for a permission code. With the code, the system will let you in, and the credit can catch up later.' },
                        { who: 'A', text: 'Does the professor usually say yes?' },
                        { who: 'B', text: 'If there are seats, I\'ve never seen one refuse.' },
                    ],
                    questions: [
                        { q: 'Why can\'t the student register for the course?', choices: ['A previous course does not appear in the record', 'The class does not have any seats available now', 'The registration period has already come to an end', 'The student did poorly in the first statistics course'], why: '예전 학교에서 들었지만 학점이 아직 입력되지 않았습니다. 마감은 금요일이라 아직 남았습니다.' },
                        { q: 'What does the staff member advise the student to do?', choices: ['Request a code from the professor', 'Wait a month for the credit to arrive', 'Take the first course one more time', 'Ask the old college to send a letter'], why: '`don\'t wait for us` 라고 하고 교수에게 성적표를 보내 허가 번호를 받으라고 했습니다.' },
                        { q: 'What does the staff member imply about the professor?', choices: ['The professor will probably agree', 'The professor is difficult to reach', 'The professor dislikes transfer students', 'The professor must check with the office'], why: '`I\'ve never seen one refuse` 는 거절하는 것을 본 적이 없다는 말입니다. 자리가 있다는 조건이 붙습니다.' },
                    ],
                },
                {
                    key: 'l-conv-10', title: '자전거 고치기', kind: 'questions', scene: '자전거 가게에서 손님과 직원이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Every time I go uphill, the chain slips. I assume I need a new chain.' },
                        { who: 'B', text: 'Maybe. Let me see. Hmm. The chain is worn, but so are the gears. If I put a new chain on old gears, it\'ll slip even more.' },
                        { who: 'A', text: 'And how much for both?' },
                        { who: 'B', text: 'About ninety.' },
                        { who: 'A', text: 'I paid a hundred and twenty for the whole bike.' },
                        { who: 'B', text: 'I get that a lot. Look, if you mostly ride on flat roads, you can keep it as it is through the summer. Just stay out of the smallest gear.' },
                        { who: 'A', text: 'I can live with that. I graduate in June anyway.' },
                    ],
                    questions: [
                        { q: 'Why does the worker not recommend replacing only the chain?', choices: ['It would make the problem worse', 'It would cost more than ninety dollars', 'The right chain is no longer made', 'The chain is still in good condition'], why: '낡은 톱니에 새 사슬을 걸면 `it\'ll slip even more` 입니다.' },
                        { q: 'Why does the customer mention the price of the bike?', choices: ['To suggest that the repair seems too expensive', 'To ask whether the shop would buy the bike', 'To show that the bike is of very high quality', 'To complain that the bike was not worth it'], why: '자전거 값이 120달러인데 수리비가 90달러라 망설인다는 뜻입니다.' },
                        { q: 'What will the customer probably do?', choices: ['Continue riding without a repair', 'Buy a new bike before the summer', 'Return in June to replace the gears', 'Pay for the chain and not the gears'], why: '`I can live with that` 는 그 정도면 견딜 만하다는 말입니다. 6월에 졸업하니 그때까지만 타면 됩니다.' },
                    ],
                },
                {
                    key: 'l-conv-11', title: '추천서 부탁', kind: 'questions', scene: '학생이 교수의 연구실에 찾아왔습니다.',
                    audio: [
                        { who: 'A', text: 'Professor Hale, would you be willing to write me a recommendation for graduate school?' },
                        { who: 'B', text: 'I\'d be glad to, but let me ask you something first. You were in my lecture of two hundred people. What would I be able to say about you?' },
                        { who: 'A', text: 'Well, I got an A.' },
                        { who: 'B', text: 'They can see that on your transcript. A good letter tells them what the grade doesn\'t. Who has watched you work?' },
                        { who: 'A', text: 'I spent last summer in Doctor Reyes\'s lab. But she isn\'t a full professor.' },
                        { who: 'B', text: 'That matters far less than students think. Ask her first. If you still need another letter, come back with your project report, and I\'ll read it before I write a word.' },
                    ],
                    questions: [
                        { q: 'Why does the professor hesitate to write the letter?', choices: ['The professor does not know the student\'s work well', 'The student did not receive a high enough grade', 'The professor has too many letters to write', 'The student asked too close to the deadline'], why: '200명 강의라 쓸 말이 없다는 것입니다. 성적은 A 였습니다.' },
                        { q: 'What does the student worry about concerning Doctor Reyes?', choices: ['Her position may not be high enough', 'She may not remember the summer', 'Her lab may have closed since then', 'She may refuse to write a letter'], why: '`she isn\'t a full professor` 가 걱정입니다. 교수는 생각보다 중요하지 않다고 답합니다.' },
                        { q: 'What does the professor offer to do?', choices: ['Write a letter after reading a report', 'Call Doctor Reyes about the summer', 'Correct the student\'s transcript soon', 'Introduce the student to a new lab'], why: '보고서를 가져오면 읽고 나서 쓰겠다고 했습니다. `before I write a word` 는 한 자라도 쓰기 전에라는 말입니다.' },
                    ],
                },
                {
                    key: 'l-conv-12', title: '공연 연습실', kind: 'questions', scene: '연극 동아리의 두 학생이 이야기합니다.',
                    audio: [
                        { who: 'A', text: 'Bad news. The music department took the rehearsal room for all of next week.' },
                        { who: 'B', text: 'All of it? We open in ten days.' },
                        { who: 'A', text: 'I know. I asked about the gym, but the echo in there is terrible.' },
                        { who: 'B', text: 'What about outside? The steps behind the art building are about as wide as the stage.' },
                        { who: 'A', text: 'And if it rains?' },
                        { who: 'B', text: 'Then we do lines in my living room. We don\'t need the full space every night. To be honest, half of us still don\'t know the second act.' },
                        { who: 'A', text: 'Including you.' },
                        { who: 'B', text: 'Especially me.' },
                    ],
                    questions: [
                        { q: 'What is the students\' problem?', choices: ['They have lost their usual place to practice', 'They have to move the date of their opening night', 'They cannot find enough people for the play', 'They were told to pay for the rehearsal room'], why: '다음 주 내내 음악과가 연습실을 쓰게 됐습니다. 공연 날짜는 그대로입니다.' },
                        { q: 'Why does one student suggest the steps behind the art building?', choices: ['Their width is similar to that of the stage', 'They are protected from the wind and rain', 'They have less of an echo than the gym does', 'They are close to where the students live'], why: '`about as wide as the stage`. 비가 오면 쓸 수 없어서 거실이라는 둘째 안이 나옵니다.' },
                        { q: 'What does the student admit at the end?', choices: ['Not having learned the second act', 'Not liking the room that was chosen', 'Having forgotten to book the room', 'Having invited too many people home'], why: '절반이 2막을 못 외웠다는 말에 너도 그렇다고 하자, `Especially me` 라고 인정합니다.' },
                    ],
                },
            ],
        },
        {
            key: 'announcement',
            title: '안내 방송',
            tip: '**무엇이 바뀌었고, 듣는 사람이 무엇을 해야 하는지** 두 가지만 잡으세요. 날짜·장소가 둘 나오면 하나는 바뀌기 전의 것입니다.',
            items: [
                {
                    key: 'l-ann-1', title: '초청 강연', kind: 'questions', scene: '수업을 시작하며 교수가 말합니다.',
                    audio: [{ who: 'A', text: 'Before we begin, a quick announcement. Next Wednesday, we will not meet in this room. Instead, please go to the auditorium in the arts building. Doctor Elena Ruiz, who designed the new city library, will be speaking about how light affects the way people use public spaces. This takes the place of our regular class, so attendance will be taken. After the talk, there will be time for questions. I would like each of you to prepare one in advance and email it to me by Tuesday night.' }],
                    questions: [
                        { q: 'What is the announcement mainly about?', choices: ['A guest talk that replaces a class', 'A tour of the new city library', 'A change in the final exam date', 'A new course on building design'], why: '`takes the place of our regular class` 가 핵심입니다. 도서관은 강연자를 소개하며 나왔습니다.' },
                        { q: 'What must students do by Tuesday night?', choices: ['Send the professor a question', 'Reserve a seat in the auditorium', 'Read an article by Doctor Ruiz', 'Sign the attendance sheet'], why: '`prepare one in advance and email it to me by Tuesday night` 에서 one 은 질문입니다.' },
                    ],
                },
                {
                    key: 'l-ann-2', title: '수영장 공사', kind: 'questions', scene: '학교 체육관의 안내 방송입니다.',
                    audio: [{ who: 'B', text: 'Attention, all swimmers. The main pool will close for repairs this Friday at noon and is expected to reopen in about two weeks. During this time, the small training pool will remain open, but only for scheduled classes. If you swim on your own, you may use the pool at Riverside High School, which has agreed to welcome our members on weekday evenings. Just show your university card at the door. There is no extra cost. Locker rooms here will stay open as usual.' }],
                    questions: [
                        { q: 'Who may use the small training pool during the repairs?', choices: ['Students in scheduled classes', 'Anyone with a university card', 'Members of the high school team', 'People who swim on their own'], why: '`only for scheduled classes`. 혼자 수영하는 사람은 고등학교 수영장으로 가야 합니다.' },
                        { q: 'What is said about the pool at Riverside High School?', choices: ['Members can use it for free on weekday evenings', 'It will be closed for repairs for two weeks', 'It has larger locker rooms than the university', 'Members must register online before visiting'], why: '평일 저녁, 추가 요금 없음(`no extra cost`), 카드만 보이면 됩니다. 2주 공사는 우리 학교 수영장입니다.' },
                    ],
                },
                {
                    key: 'l-ann-3', title: '현장 학습 준비', kind: 'questions', scene: '지질학 수업에서 교수가 말합니다.',
                    audio: [{ who: 'A', text: 'A few reminders about Saturday\'s trip to the canyon. The bus leaves from the north parking lot at seven, not from the main gate as it says on your schedule. The gate is closed on weekends. Bring at least two liters of water, and wear shoes you don\'t mind ruining, because part of the trail follows a stream. You do not need to bring rock hammers. The canyon is a protected area, so we will be taking photographs and notes, and nothing else. If the forecast calls for thunderstorms, I will email everyone by six that morning.' }],
                    questions: [
                        { q: 'What mistake does the professor correct?', choices: ['The place where the bus will leave', 'The time when the bus will leave', 'The amount of water that is needed', 'The day on which the trip will be held'], why: '일정표에는 정문이라고 적혀 있지만 북쪽 주차장입니다. 시각(7시)이 바뀌었다는 말은 없습니다.' },
                        { q: 'Why should students leave their rock hammers at home?', choices: ['Taking samples is not allowed there', 'The hammers are too heavy to carry', 'The professor will provide the tools', 'The rocks are dangerous when wet'], why: '`protected area`(보호 구역)라 사진과 기록만 남깁니다. 돌을 가져올 수 없다는 뜻입니다.' },
                        { q: 'What will the professor do if storms are expected?', choices: ['Contact students early on Saturday', 'Move the class to the north building', 'Wait for the students at the gate', 'Cancel the bus on Friday evening'], why: '`by six that morning` 에서 that morning 은 떠나는 토요일 아침입니다.' },
                    ],
                },
                {
                    key: 'l-ann-4', title: '장학금 설명회', kind: 'questions', scene: '학생 라운지의 안내입니다.',
                    audio: [{ who: 'B', text: 'If you are thinking about studying abroad next year, listen up. The deadline for the Global Scholars award has been moved forward by two weeks, to October fifteenth. Every year, strong applicants miss out for the same reason: they ask for recommendation letters too late. So talk to your professors this week. If you are not sure how to write your personal statement, drop by our workshop on Thursday at four, in the student center. You don\'t have to sign up, but do bring a draft, even a rough one.' }],
                    questions: [
                        { q: 'What does the speaker say about the deadline?', choices: ['It is earlier than it was before', 'It has been extended by two weeks', 'It is the same as it was last year', 'It will be announced on Thursday'], why: '`moved forward` 는 앞당겨졌다는 뜻입니다. 늘어났다고 듣기 쉬운 표현입니다.' },
                        { q: 'What common mistake does the speaker mention?', choices: ['Waiting too long to request letters', 'Writing a statement that is too rough', 'Forgetting to sign up for the workshop', 'Applying to too many programs at once'], why: '`they ask for recommendation letters too late`. 거친 초안은 가져와도 된다고 했습니다.' },
                    ],
                },
                {
                    key: 'l-ann-5', title: '실험실 안전', kind: 'questions', scene: '화학 실험 조교가 말합니다.',
                    audio: [{ who: 'A', text: 'Good afternoon, everyone. Starting today, there is a new procedure for broken glass. Until now, you have been putting it in the regular trash, and last week one of the cleaning staff was cut. From now on, all broken glass goes in the blue box next to the sink. Please don\'t pick it up with your hands, even with gloves on. Use the brush and pan on the wall. And if you do get hurt, no matter how small the cut is, tell me before you leave.' }],
                    questions: [
                        { q: 'Why was the procedure changed?', choices: ['A worker was injured by broken glass', 'A student forgot to wear lab gloves', 'The regular trash was filling up fast', 'The blue box had been placed too high'], why: '지난주에 청소하는 분이 베였습니다.' },
                        { q: 'How should students pick up broken glass?', choices: ['With a brush and pan', 'With a pair of gloves', 'With a wet paper towel', 'With help from the staff'], why: '`even with gloves on` 이라고 했으니 장갑을 껴도 손으로는 안 됩니다. 들은 낱말이지만 하지 말라는 쪽입니다.' },
                    ],
                },
                {
                    key: 'l-ann-6', title: '도서관 밤샘 개방', kind: 'questions', scene: '도서관에서 나오는 안내 방송입니다.',
                    audio: [{ who: 'B', text: 'May I have your attention, please. Beginning this Sunday and continuing through the end of final exams, the first and second floors of the library will remain open all night. The upper floors will close at eleven, as usual. After midnight, the front doors will be locked, and you will need your student card to get in. Guests who are already inside are welcome to stay, but they will not be able to come back in once they leave. Free coffee will be available in the lobby from ten p.m. until it runs out, which, last year, was about ten fifteen.' }],
                    questions: [
                        { q: 'What will change beginning on Sunday?', choices: ['Part of the library will stay open overnight', 'The upper floors will close earlier than usual', 'Guests will no longer be allowed in the library', 'Student cards will be required at all hours'], why: '1·2층만 밤새 엽니다. 위층은 `as usual`, 곧 평소대로 11시에 닫습니다.' },
                        { q: 'What does the speaker imply about the coffee?', choices: ['It will be gone very quickly', 'It was not popular last year', 'It will be served every hour', 'It is only for library guests'], why: '작년에는 10시에 시작해 10시 15분쯤 동났다는 농담입니다. 마시려면 서둘러야 합니다.' },
                    ],
                },
                {
                    key: 'l-ann-7', title: '보고서 내는 방법', kind: 'questions', scene: '교수가 수업 끝에 말합니다.',
                    audio: [{ who: 'A', text: 'Before you pack up, one thing about your research papers. In the past I have asked for one long paper at the end of the term. This year I am breaking it into three parts. You will hand in a question in week four, a list of sources in week seven, and the paper itself in week twelve. Now, the first two are not graded. I know what some of you are thinking, and no, that does not make them optional. If I do not have your question and your sources, I will not accept the paper. The reason is simple. Most of the weak papers I have read began with a question nobody could answer.' }],
                    questions: [
                        { q: 'What is different this year?', choices: ['The paper is completed in several steps', 'The paper is much shorter than before', 'The paper is no longer part of the grade', 'The paper is due earlier in the term'], why: '`breaking it into three parts`. 점수가 없는 것은 앞의 두 단계입니다.' },
                        { q: 'What will happen if a student skips the first two parts?', choices: ['The final paper will not be accepted', 'The student will lose a few points', 'The student will have to choose a new topic', 'The deadline will be moved to week twelve'], why: '점수가 없어도 `optional` 은 아니며, 없으면 보고서를 받지 않는다고 했습니다.' },
                        { q: 'Why did the professor make the change?', choices: ['Poor papers often started from poor questions', 'Students complained about writing long papers', 'The term has become shorter than it used to be', 'Too many students handed in their papers late'], why: '마지막 문장이 까닭입니다. `The reason is simple` 뒤를 들으세요.' },
                    ],
                },
                {
                    key: 'l-ann-8', title: '중고 장터', kind: 'questions', scene: '기숙사 대표가 학생들에게 말합니다.',
                    audio: [{ who: 'B', text: 'Hi, everybody. The end-of-year swap is this Saturday in the courtyard. Here is how it works. You bring things you no longer want, and for each item you get one ticket. Each ticket can be exchanged for anything on the tables. It does not matter whether you brought a lamp or a spoon. One thing in, one thing out. Please don\'t bring clothes this time. Last spring we were left with eleven bags of them, and I drove them to the charity shop myself, in three trips. Whatever remains at four o\'clock will be picked up by the city, so come early if you want the good stuff.' }],
                    questions: [
                        { q: 'How can a student get an item at the event?', choices: ['By giving a ticket received for another item', 'By paying a small amount to the organizer', 'By offering something of the same value', 'By helping to set up tables in the courtyard'], why: '내놓은 물건 하나마다 표 하나를 받습니다. 램프든 숟가락이든 상관없다고 했으니 값은 따지지 않습니다.' },
                        { q: 'Why are clothes not allowed this year?', choices: ['Too many were left over last time', 'The charity shop has run out of space', 'Students argued about their value', 'The city refuses to pick them up'], why: '지난봄에 열한 자루가 남아 직접 세 번이나 실어 날랐습니다.' },
                    ],
                },
                {
                    key: 'l-ann-9', title: '연구 참가자 모집', kind: 'questions', scene: '심리학 수업에 대학원생이 찾아와 말합니다.',
                    audio: [{ who: 'A', text: 'Hi, I\'m Priya, a graduate student in the sleep lab. I\'m looking for thirty volunteers for a two-week study. You would wear a wristband at night and answer three short questions each morning. That\'s it. You sleep in your own bed. We pay forty dollars, but only if you complete all fourteen days, because a missing day makes the rest of the data very hard to use. If you work night shifts or have traveled across time zones this month, I\'m afraid we can\'t include you. If you\'re interested, please don\'t tell me now. Take a card, think about it, and email me by Wednesday.' }],
                    questions: [
                        { q: 'What would participants have to do?', choices: ['Wear a device while they sleep at home', 'Spend two weeks sleeping in the lab', 'Write a long report every morning', 'Attend three interviews with Priya'], why: '`You sleep in your own bed` 라고 했으니 집에서 잡니다. 아침마다 짧은 질문 셋에 답합니다.' },
                        { q: 'Who would not be able to participate?', choices: ['A student who works overnight', 'A student who lives off campus', 'A student who sleeps very little', 'A student who is taking this class'], why: '밤 근무를 하거나 이달에 시간대를 넘어 여행한 사람은 빠집니다. 적게 자는 사람 이야기는 없었습니다.' },
                        { q: 'Why are volunteers paid only after fourteen days?', choices: ['Incomplete data is of little use', 'The lab receives its money late', 'Most people quit on the first day', 'The wristbands must be returned'], why: '`a missing day makes the rest of the data very hard to use` 가 까닭입니다.' },
                    ],
                },
                {
                    key: 'l-ann-10', title: '버스 노선 바뀜', kind: 'questions', scene: '학생회의 팟캐스트에 나온 소식입니다.',
                    audio: [{ who: 'B', text: 'And now some news about getting around. Starting in March, the blue line will no longer stop at the medical center. I know, a lot of you use that stop. The city says the turn there is too tight for the new electric buses, which are longer than the old ones. You have two options. You can get off at Pine Street and walk about six minutes, or you can change to the number fourteen, which still goes right to the door. The good news is that the blue line will now run every eight minutes instead of every fifteen. So you may end up getting there faster, even with the walk.' }],
                    questions: [
                        { q: 'Why will the blue line skip the medical center?', choices: ['The new buses are too long to turn there', 'Very few students have been using the stop', 'The road is being repaired until March', 'The number fourteen has replaced the line'], why: '새 전기 버스가 길어서 `the turn there is too tight` 입니다. 그 정류장을 쓰는 학생은 많다고 했습니다.' },
                        { q: 'Why might some trips become shorter?', choices: ['The blue line will come more often', 'The electric buses travel at higher speed', 'The stop at Pine Street will be removed', 'The walk will be shorter than it was before'], why: '15분마다 오던 것이 8분마다 오니 기다리는 시간이 줍니다. 버스가 더 빠르다는 말은 없었습니다.' },
                    ],
                },
            ],
        },
        {
            key: 'talk',
            title: '강의',
            tip: '첫 두 문장에서 주제를, `but`, `however`, `so` 뒤에서 요지를 잡으세요. 예가 나오면 **무엇의 예인지**를 함께 적습니다. 메모는 낱말 몇 개면 됩니다. 문장으로 쓰면 다음 말을 놓칩니다.',
            items: [
                {
                    key: 'l-talk-1', title: '심리학: 고르기의 피로', kind: 'questions', scene: '심리학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'Most of us assume that having more options is always better. But think about the last time you tried to pick a movie to watch at home. Did you spend twenty minutes scrolling and then give up? Psychologists call this choice overload. In one well-known study, a store set up a table with samples of jam. On some days there were twenty-four kinds, and on other days only six. The big table attracted more people. But here is the interesting part. People who stopped at the small table were far more likely to actually buy a jar. Now, I should add that later studies have not always found the same result. When people already know what they like, a long list doesn\'t bother them at all. A coffee expert is happy to see forty kinds of beans. So the problem is not simply the number of options. It is having many options and no clear way to compare them. That is why good websites give you filters. They don\'t remove choices. They give you a way to ignore most of them.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Why too many options can make choosing difficult', 'How stores decide which products to give away', 'Why people prefer to watch movies in their homes', 'How websites collect information on customers'], why: '영화·잼·웹사이트는 모두 "고를 것이 많을 때"의 예입니다.' },
                        { q: 'What did the study with jam find?', choices: ['The smaller display led more people to buy', 'The larger display was ignored by shoppers', 'The number of kinds had no effect on sales', 'Shoppers disliked most of the free samples'], why: '큰 상은 사람을 더 모았지만, 산 비율은 작은 상이 훨씬 높았습니다.' },
                        { q: 'Why does the speaker mention a coffee expert?', choices: ['To show that knowledge makes many options easier', 'To prove that coffee is more popular than jam', 'To explain why stores hire people with training', 'To describe someone who dislikes long lists'], why: '이미 좋아하는 것을 아는 사람은 긴 목록이 괴롭지 않다는 말의 예입니다.' },
                        { q: 'According to the speaker, what do filters on websites do?', choices: ['They help people leave out most of the options', 'They reduce the number of products for sale', 'They recommend the products experts prefer', 'They prevent people from comparing prices'], why: '`They don\'t remove choices. They give you a way to ignore most of them.` 상품 수가 줄어드는 것이 아닙니다.' },
                    ],
                },
                {
                    key: 'l-talk-2', title: '생물: 겨울을 나는 개구리', kind: 'questions', scene: '생물학 팟캐스트의 일부입니다.',
                    audio: [{ who: 'B', text: 'Today I want to talk about an animal that survives winter by freezing. I mean that literally. The wood frog lives as far north as Alaska. When the temperature drops, it doesn\'t dig deep into the ground or swim to the bottom of a lake. It just sits under some leaves and turns to ice. Its heart stops. It stops breathing. If you picked one up, it would feel like a stone. So why doesn\'t it die? The danger in freezing is that ice crystals form inside the cells and tear them apart. The frog avoids this with sugar. As ice begins to form on its skin, its liver releases huge amounts of glucose into the blood. The sugar is carried into the cells and keeps the water there from freezing. Ice does form, but only in the spaces between the cells. In spring, the frog melts from the inside out, and within a day it\'s hopping around. Doctors are very interested in this. At the moment, a human heart for transplant can be kept outside the body for only a few hours. If we could freeze organs safely, the way this frog does, that could change everything.' }],
                    questions: [
                        { q: 'What is the main topic of the talk?', choices: ['How an animal survives being frozen', 'Why some frogs move north in winter', 'How doctors keep human hearts healthy', 'Why sugar is harmful to living cells'], why: '숲개구리가 얼고도 사는 방법이 주제이고, 장기 이식은 그 쓸모를 말하는 끝부분입니다.' },
                        { q: 'What role does sugar play in the frog\'s body?', choices: ['It keeps the inside of the cells from freezing', 'It gives the frog enough energy to dig a hole', 'It makes the frog\'s heart beat more quickly', 'It melts the ice between the cells in spring'], why: '포도당이 세포 안의 물이 얼지 않게 합니다. 얼음은 세포 **사이**에만 생깁니다.' },
                        { q: 'What does the speaker say about the frog in winter?', choices: ['Its heart and breathing stop completely', 'It sleeps at the bottom of a deep lake', 'It wakes up every few days to eat leaves', 'It stays warm by hiding under the ground'], why: '호수 바닥이나 땅속으로 가지 **않는다**고 했습니다. 부정문에 나온 낱말이 틀린 보기로 나왔습니다.' },
                        { q: 'Why does the speaker mention heart transplants?', choices: ['To point out a possible use of this research', 'To give an example of a dangerous operation', 'To compare the hearts of frogs and humans', 'To explain why frogs are used in hospitals'], why: '장기를 안전하게 얼릴 수 있다면 모든 것이 바뀔 것이라고 했습니다. 연구가 어디에 쓰일지 말한 것입니다.' },
                    ],
                },
                {
                    key: 'l-talk-3', title: '역사: 표준시가 생긴 날', kind: 'questions', scene: '역사 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'If I asked you what time it is, you would look at your phone, and everyone in this room would give me the same answer. In the early eighteen hundreds, that wasn\'t true. Each town set its clocks by the sun. Noon was simply when the sun was highest, so when it was noon in one city, it might be ten minutes past noon in a city to the east. And honestly, nobody cared. If a journey takes two days by horse, ten minutes means nothing. What changed everything was the railroad. Suddenly people were moving fast enough for those minutes to matter. Imagine two trains sharing one track, and each driver is using a different clock. That is not just inconvenient. It\'s deadly. So in eighteen eighty-three, railroad companies in North America divided the continent into zones and agreed on a single time within each one. Notice who made that decision. It wasn\'t the government. In fact, the United States did not make these zones law until nineteen eighteen. For thirty-five years, the country ran on time that had been invented by private companies, simply because it worked.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['How shared time zones came to be used', 'Why early railroads were often dangerous', 'How people measured time using the sun', 'Why governments took over the railroads'], why: '해로 정하던 시각 → 철도 → 시간대 → 법의 차례로, 표준 시간대가 생긴 이야기입니다.' },
                        { q: 'Why did time differences between towns not matter at first?', choices: ['Travel was too slow for minutes to be important', 'Most people did not own a clock or a watch', 'Towns were built very close to one another', 'The sun was a more accurate guide than clocks'], why: '`If a journey takes two days by horse, ten minutes means nothing` 이 근거입니다.' },
                        { q: 'Why does the speaker mention two trains on one track?', choices: ['To show why using different clocks was a danger', 'To explain why railroads built additional tracks', 'To describe an accident that happened in 1883', 'To argue that train drivers needed more training'], why: '서로 다른 시계를 쓰면 부딪힐 수 있다는 가정(`Imagine`)입니다. 실제로 있었던 사고를 말한 것이 아닙니다.' },
                        { q: 'What does the speaker find notable about the 1883 decision?', choices: ['It was made by companies, not by the government', 'It was accepted only after thirty-five years', 'It was copied from a system used in Europe', 'It was opposed by most of the railroad workers'], why: '`Notice who made that decision. It wasn\'t the government.` 35년은 법이 될 때까지 걸린 시간이고, 그동안에도 널리 쓰였습니다.' },
                    ],
                },
                {
                    key: 'l-talk-4', title: '예술: 고친 자리를 드러내기', kind: 'questions', scene: '미술 강의의 일부입니다.',
                    audio: [{ who: 'B', text: 'When a museum repairs a broken vase, visitors often expect the damage to disappear. For a long time, that was the goal. A skilled restorer would fill the cracks, match the paint, and leave no sign of the work. Today, most conservators would say that is a kind of lie. If you can\'t tell which parts are original, you may end up admiring something that was painted last year. So there is a rule many of them follow, sometimes called the six-foot, six-inch rule. From six feet away, the repair should not catch your eye, so you can enjoy the object as a whole. But from six inches away, you should be able to see exactly what was added. There\'s a second rule, and I think it\'s even more important. Whatever you do should be reversible. Use glue that can be dissolved. Use paint that can be removed. Why? Because the restorers of the past were also sure that they were right. Some of them used strong cement on ancient statues, and it did more harm than the original break. A good conservator assumes that someone, someday, will know better.' }],
                    questions: [
                        { q: 'What is the speaker\'s main point?', choices: ['Modern repairs should be visible and removable', 'Museums should never repair damaged objects', 'Ancient artists used better glue than we do', 'Visitors prefer objects with visible cracks'], why: '두 규칙(가까이 보면 보이게, 되돌릴 수 있게)이 강의의 뼈대입니다.' },
                        { q: 'According to the six-foot, six-inch rule, what should a viewer notice?', choices: ['The repair only when standing very close', 'The repair only when standing far away', 'The size of the object before the repair', 'The name of the person who repaired it'], why: '6피트(약 1.8m)에서는 눈에 띄지 않고, 6인치(약 15cm)에서는 보여야 합니다.' },
                        { q: 'Why does the speaker mention cement?', choices: ['To give an example of a harmful past repair', 'To name a material that is easy to dissolve', 'To explain how ancient statues were built', 'To recommend a strong material for statues'], why: '옛 복원가들도 옳다고 믿었지만 오히려 해를 끼친 예입니다. 그래서 되돌릴 수 있어야 합니다.' },
                        { q: 'What does the speaker imply at the end?', choices: ['Future experts may improve on today\'s methods', 'Conservators today make very few mistakes', 'Old statues will soon be impossible to save', 'Museums should hire more experienced staff'], why: '`someone, someday, will know better` 는 언젠가 더 잘 아는 사람이 나온다는 뜻입니다. 지금의 방법도 틀릴 수 있다는 겸손입니다.' },
                    ],
                },
                {
                    key: 'l-talk-5', title: '경제: 줄이 길어지는 까닭', kind: 'questions', scene: '경영학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'Let\'s talk about something you all hate: waiting in line. Suppose a coffee shop has one worker who can serve sixty customers an hour, and about forty-five customers arrive every hour. On paper, there should be no problem. The worker has time to spare. So why is there still a line? The answer is variation. Customers don\'t arrive one per minute like parts in a factory. Five come in together, and then nobody comes for a while. The worker can\'t save up those empty minutes and use them later. Once they\'re gone, they\'re gone. And the busier the worker is, the worse this gets. Going from fifty percent busy to sixty percent adds only a little to the wait. But going from eighty-five to ninety-five percent can make it several times longer. Managers often get this wrong. They see a worker standing still and think, that\'s waste. They cut the staff until everyone is busy all the time, and then they wonder why customers are leaving. So a little idle time is not waste. It\'s the price of a short line.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Why lines form even when workers have enough time', 'How coffee shops can attract many more customers', 'Why factory work is more regular than other work', 'How managers should train their newest employees'], why: '첫 물음 `So why is there still a line?` 에 답하는 강의입니다.' },
                        { q: 'What does the speaker mean by "variation"?', choices: ['Customers arrive at irregular times', 'Customers order many kinds of drinks', 'Workers serve people at the same speed', 'Shops open at different times each day'], why: '다섯 명이 한꺼번에 오고 한동안 아무도 오지 않는다는 설명이 바로 이어집니다.' },
                        { q: 'What happens when a worker goes from 85 to 95 percent busy?', choices: ['Waiting times become much longer', 'Waiting times stay almost the same', 'The shop begins to save more money', 'Customers begin to arrive together'], why: '조금만 느는 것은 50에서 60으로 갈 때입니다. 숫자 두 쌍을 나눠 들어야 합니다.' },
                        { q: 'What is the speaker\'s opinion of idle time?', choices: ['A small amount of it is useful', 'It is a sign of poor management', 'It should be used for cleaning', 'It can be saved for busy hours'], why: '`It\'s the price of a short line` 은 짧은 줄을 위해 치를 만한 값이라는 뜻입니다. 빈 시간을 모아 둘 수 없다고도 했습니다.' },
                    ],
                },
                {
                    key: 'l-talk-6', title: '언어학: 이름이 없는 색', kind: 'questions', scene: '언어학 강의의 일부입니다. (조금 어려움)',
                    audio: [{ who: 'B', text: 'Here is a question that has kept linguists busy for more than a century. Does the language you speak shape what you are able to see? Take color. Russian has no single word for blue. It has one word for light blue and another for dark blue, and speakers treat them as separate colors, much the way English speakers treat red and pink. So do Russians see blue differently? In one experiment, volunteers were shown three blue squares and asked which two matched. Russian speakers were slightly faster when the squares fell on opposite sides of their light and dark boundary. English speakers showed no such advantage. Now, before you run off and tell your friends that language controls the mind, look at the size of the effect. We are talking about a fraction of a second. And when the Russian speakers were asked to repeat numbers silently during the task, which kept the language part of the brain occupied, the advantage vanished. That tells us something important. Their eyes were not different. Rather, the words were quietly helping them sort what they saw. So I would put it this way: language is less like a pair of glasses you can never take off, and more like a helpful assistant who whispers suggestions.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Whether language influences the way people perceive color', 'Why Russian has a larger number of color words than English', 'How children learn the names of colors in two languages', 'Whether some people are unable to see the color blue'], why: '첫 물음 `Does the language you speak shape what you are able to see?` 에 색을 예로 들어 답합니다.' },
                        { q: 'Why does the speaker mention red and pink?', choices: ['To help listeners understand how Russians treat two blues', 'To identify two colors that Russian speakers often confuse', 'To describe the squares that were used in the experiment', 'To show that English has more color words than Russian'], why: '영어에서 red 와 pink 를 다른 색으로 여기듯, 러시아어에서는 두 파랑이 다른 색이라는 비유입니다.' },
                        { q: 'What happened when Russian speakers repeated numbers silently?', choices: ['They lost their advantage in the task', 'They became even faster at matching', 'They began to confuse the two blues', 'They refused to finish the experiment'], why: '`the advantage vanished`. 언어를 맡은 부분이 바빠지자 도움이 사라졌으니, 눈이 아니라 낱말이 돕고 있었던 것입니다.' },
                        { q: 'What does the speaker mean by comparing language to an assistant?', choices: ['It offers help but does not determine what we see', 'It must be trained before it becomes really useful', 'It works better in some languages than in others', 'It permanently changes the way that our eyes work'], why: '벗을 수 없는 안경이 아니라 제안을 속삭이는 조수. 영향은 있지만 지배하지는 않는다는 뜻입니다. `less like A, more like B` 를 들으세요.' },
                    ],
                },
                {
                    key: 'l-talk-7', title: '환경: 늑대가 돌아온 뒤', kind: 'questions', scene: '생태학 강의의 일부입니다.',
                    audio: [{ who: 'B', text: 'You may have heard the story of the wolves in Yellowstone. It goes like this. Wolves disappeared from the park in the nineteen twenties. Without them, elk multiplied and ate the young trees along the rivers. In nineteen ninety-five, wolves were brought back. Elk numbers fell, the trees recovered, birds and beavers returned, and everything was fine again. It is a beautiful story, and parts of it are true. Elk numbers did fall, and in some places the willows did grow taller. But when researchers looked more closely, they found a messier picture. Bears and human hunters were also killing elk during those years. And along many streams, the willows hardly recovered at all. Why not? Because beavers had left decades earlier. Without their dams, the streams had cut deep into the ground, and the soil around them had dried out. Taking away the elk could not bring the water back. So what is the lesson here? It is not that wolves don\'t matter. It is that removing a species can push a system into a new state, and putting the species back does not simply press rewind.' }],
                    questions: [
                        { q: 'What is the speaker\'s main point?', choices: ['Returning a species may not fully restore an ecosystem', 'Wolves should never have been brought back to the park', 'Hunting was the only real cause of the fall in elk numbers', 'Beavers are more useful to forests than wolves or bears are'], why: '마지막 문장이 요지입니다. 늑대가 소용없다는 말이 아니라고(`It is not that ...`) 미리 막아 두었습니다.' },
                        { q: 'Why does the speaker first tell the popular version of the story?', choices: ['To point out later that it is too simple', 'To show that researchers agree about it', 'To explain how wolves hunt in the winter', 'To encourage students to visit the park'], why: '`But when researchers looked more closely, they found a messier picture` 로 뒤집으려고 먼저 들려준 것입니다.' },
                        { q: 'Why did many willows fail to recover?', choices: ['The ground near the streams had become too dry', 'The elk continued to eat them in great numbers', 'The beavers used them to build too many dams', 'The bears damaged them while looking for food'], why: '비버가 떠나 둑이 없어지고, 물길이 깊이 파이며 둘레의 흙이 말랐습니다.' },
                        { q: 'What does the speaker mean by "press rewind"?', choices: ['Return to an earlier condition', 'Repeat the same experiment', 'Watch a recording of the past', 'Slow down a natural process'], why: '되감기 단추처럼 예전으로 돌아가는 것을 말합니다.' },
                    ],
                },
                {
                    key: 'l-talk-8', title: '건축: 아치가 서 있는 까닭', kind: 'questions', scene: '건축사 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'Let\'s talk about why arches stand up. Stone is a strange building material. Push on it, and it is enormously strong. Pull on it, and it cracks. Now imagine a flat stone beam resting on two columns. Its own weight makes it sag a little in the middle, so the top is being squeezed and the bottom is being pulled. That is why Greek temples have so many columns standing so close together. A longer beam would have broken. The arch gets around the problem. Each stone in an arch is shaped like a wedge, and it leans on its neighbors. The weight travels around the curve, from stone to stone, and every one of them is squeezed. Nothing is pulled. But there is a price. At the bottom, an arch pushes outward as well as down. If nothing holds the sides, they slide apart, and the whole thing comes down. So the Romans put their arches in rows, each one pressing against the next, with something very heavy at the two ends. There is also a practical problem. Until the final stone at the top is in place, an arch cannot hold itself up at all. Builders had to support it with a wooden frame, and then, at the end, take the frame away. I imagine that was a quiet moment.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['How arches solve a weakness of stone', 'Why Roman arches were made of wood', 'How Greek temples were decorated', 'Why ancient buildings fell down'], why: '당기면 깨지는 돌의 약점을 아치가 어떻게 피하는지 설명합니다.' },
                        { q: 'Why does the speaker mention Greek temples?', choices: ['To show the limits of using flat stone beams', 'To give an early example of an arch in use', 'To argue that the Greeks copied the Romans', 'To explain why columns need to be heavy'], why: '기둥이 촘촘한 것은 들보가 길면 부러지기 때문입니다.' },
                        { q: 'Why were Roman arches often built in rows?', choices: ['So that each arch would support the next', 'So that fewer stones would be necessary', 'So that the wooden frame could be reused', 'So that the building would look longer'], why: '아치는 아래에서 바깥으로 밉니다. 옆 아치가 서로 버텨 주고, 양 끝은 무거운 것으로 막았습니다.' },
                        { q: 'What does the speaker suggest by saying "that was a quiet moment"?', choices: ['Builders were nervous about whether it would stand', 'Builders removed the frame late at night in secret', 'Builders were too tired to celebrate their success', 'Builders were not allowed to speak while working'], why: '틀을 치우는 순간 서 있을지 무너질지 드러나니 모두 숨을 죽였으리라는 상상입니다.' },
                    ],
                },
                {
                    key: 'l-talk-9', title: '천문: 별빛에 적힌 것', kind: 'questions', scene: '천문학 강의의 일부입니다.',
                    audio: [{ who: 'B', text: 'In eighteen thirty-five, the philosopher Auguste Comte named something that he believed human beings would never know: what the stars are made of. It seemed a safe bet. Nobody was ever going to go and collect a sample. He was proved wrong within about twenty-five years. Here is how. If you pass sunlight through a prism, you get a rainbow. But look carefully, and the rainbow is crossed by hundreds of thin dark lines, as if someone had erased tiny pieces of it. People had noticed the lines earlier, but no one knew what they meant. Then two German scientists, Kirchhoff and Bunsen, began heating different elements in the laboratory. They found that each element gives off its own particular set of colors. And when they compared, some of those colors sat exactly where the dark lines were in sunlight. The gas around the sun was absorbing them. In other words, the lines were a kind of signature. Sodium was there. So was iron. What I like about this story is that Comte\'s reasoning was perfectly sensible. We really can\'t collect a sample. His mistake was to assume that touching a thing is the only way to find out what it is made of.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['How scientists learned the composition of the stars', 'How a philosopher collected samples of the sun', 'Why rainbows appear to have so many colors in them', 'Why early telescopes could not see the distant stars'], why: '불가능하다던 것을 빛의 검은 줄로 알아낸 이야기입니다.' },
                        { q: 'What did Kirchhoff and Bunsen discover?', choices: ['Every element has its own pattern of colors', 'Sunlight contains colors invisible to the eye', 'The sun is heated by sodium and by iron', 'The dark lines were caused by a faulty prism'], why: '`each element gives off its own particular set of colors`. 그 자리가 햇빛의 검은 줄과 맞았습니다.' },
                        { q: 'Why does the speaker use the word "signature"?', choices: ['The lines identify which elements are present', 'The lines were first drawn by a famous scientist', 'The lines look like letters written by hand', 'The lines prove who made the discovery first'], why: '서명을 보면 누구인지 알듯, 줄을 보면 어떤 원소인지 압니다.' },
                        { q: 'What does the speaker think of Comte\'s claim?', choices: ['It was reasonable but rested on a false assumption', 'It was foolish because samples were easy to collect', 'It was correct until scientists could travel in space', 'It was copied from two German scientists of the time'], why: '`perfectly sensible` 이라 했지만, 만져야만 안다고 여긴 것이 잘못이었습니다.' },
                    ],
                },
                {
                    key: 'l-talk-10', title: '경영: 돌아온 비행기만 세면', kind: 'questions', scene: '경영학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'I want to tell you about a mistake that is very easy to make. During the Second World War, the American military studied the bombers that came back from missions. They counted the bullet holes and noticed a pattern. There were many holes in the wings and the body, and relatively few in the engines. So where would you add armor? The obvious answer is the places with the most holes. A statistician named Abraham Wald said no. Put it where the holes are not. His reasoning was this. Enemy fire was hitting the planes more or less everywhere. But the study included only the planes that had returned. If engines rarely showed damage, it was because the planes hit in the engine never came home. Now, why am I telling you this in a business class? Because every year someone publishes a book about the habits of successful companies. They took risks. They ignored their critics. Well, perhaps they did. But how many companies took the same risks, ignored the same critics, and went bankrupt? Nobody interviews them. So whenever you look at a set of winners, ask yourself who is missing from the room.' }],
                    questions: [
                        { q: 'What mistake does the speaker warn about?', choices: ['Drawing conclusions only from those that survived', 'Spending too much money on protecting equipment', 'Ignoring the advice of critics inside a company', 'Comparing modern companies with the military'], why: '돌아온 비행기만 본 것과 성공한 회사만 본 것이 같은 잘못입니다.' },
                        { q: 'Why did returning planes have few holes in their engines?', choices: ['Planes that were hit there did not return', 'Engines were protected by thicker armor', 'Enemies aimed mostly at the wings', 'Engines were repaired before the study'], why: '엔진에 맞은 비행기는 `never came home`, 곧 돌아오지 못했습니다. 총알은 어디에나 고루 맞고 있었습니다.' },
                        { q: 'What does the speaker imply about books on successful companies?', choices: ['They leave out companies that failed doing the same things', 'They are written by people who have never run a company', 'They give advice that is too cautious for new businesses', 'They describe habits that the companies do not really have'], why: '같은 위험을 무릅쓰고 망한 회사는 아무도 인터뷰하지 않습니다. 그런 습관이 정말 있었을 수는 있다고(`perhaps they did`) 했습니다.' },
                        { q: 'What does "who is missing from the room" refer to?', choices: ['Cases that are absent from the evidence', 'Students who did not come to the class', 'Experts who refused to give an interview', 'Soldiers who were not part of the study'], why: '자료에 들어오지 못한 실패 사례를 빗댄 말입니다. 앞의 예를 모두 묶는 표현입니다.' },
                    ],
                },
                {
                    key: 'l-talk-11', title: '음악: 조율의 타협', kind: 'questions', scene: '음악 이론 강의의 일부입니다. (조금 어려움)',
                    audio: [{ who: 'B', text: 'Here is a secret that piano tuners know and most pianists don\'t. Every piano is slightly out of tune, on purpose. Let me explain. When two notes sound sweet together, it is usually because their frequencies form a simple ratio. An octave is two to one. A fifth, say from C up to G, is three to two. So far, so good. Now suppose you start on a low C and tune upward in perfect fifths, one after another. After twelve of them, you should arrive at C again, seven octaves higher. And you almost do. But not quite. You end up a little too high, by about a quarter of the distance between two neighboring keys. The numbers simply refuse to fit, and no amount of skill will fix that. For centuries, tuners hid the error in a few combinations of notes that composers then avoided. Those combinations sounded so harsh that one of them was known as the wolf. The modern solution is different. We take the error and spread it evenly over all twelve fifths, so that each is off by an amount most people never notice. You could say we gave up perfect sweetness in a few keys in order to play acceptably in all of them.' }],
                    questions: [
                        { q: 'What is the talk mainly about?', choices: ['Why pianos cannot be tuned perfectly', 'Why pianists should tune their own pianos', 'How composers learned to imitate animals', 'How the number of piano keys has changed'], why: '순수한 비율로는 열두 음이 맞아떨어지지 않아 조금씩 어긋나게 조율한다는 이야기입니다.' },
                        { q: 'What happens after tuning twelve perfect fifths?', choices: ['The final note is slightly higher than it should be', 'The final note is exactly seven octaves above the first', 'The notes in the middle become too low to hear', 'The strings break because they have been pulled tight'], why: '`You almost do. But not quite. You end up a little too high`. 거의 맞다는 말 뒤의 But 이 핵심입니다.' },
                        { q: 'What was "the wolf"?', choices: ['A combination of notes that sounded unpleasant', 'A tool used for finding errors in the tuning', 'A piece of music that was very hard to play', 'A tuner known for having an excellent ear'], why: '오차를 몰아넣어 거칠게 울리던 음의 조합입니다. 작곡가들이 피했습니다.' },
                        { q: 'How does modern tuning deal with the error?', choices: ['It divides the error equally among the notes', 'It hides the error in notes that are rarely used', 'It removes the error by using better strings', 'It leaves the error for the pianist to correct'], why: '`spread it evenly over all twelve fifths`. 몇 군데에 숨기는 것은 옛 방법입니다.' },
                    ],
                },
                {
                    key: 'l-talk-12', title: '고고학: 쓰레기가 말해 주는 것', kind: 'questions', scene: '고고학 강의의 일부입니다.',
                    audio: [{ who: 'A', text: 'If you want to know how people really lived, don\'t start with their palaces. Start with their garbage. Kings decide what to carve on a wall. Nobody decides what their trash will say about them. Let me give you a modern example. In the nineteen seventies, an archaeologist named William Rathje began sorting household garbage in Tucson, Arizona. His team also asked people in the area what they ate and drank. The two accounts did not match. Residents reported drinking far less beer than their empty cans suggested, and eating far more healthy food than they actually did. They weren\'t necessarily lying. Most of us have a picture of ourselves that is a bit out of date, or a bit too kind. Now, garbage has its own problems as a source. Bones survive, but vegetables rot, so an ancient dump can make a village look as if it lived on meat alone. And things that were valuable, such as metal, were melted down and used again, which means they hardly appear at all. So we need both. Writing tells us what people wanted to be remembered for. Garbage tells us what they did on an ordinary Tuesday.' }],
                    questions: [
                        { q: 'What is the speaker\'s main point?', choices: ['Trash can reveal facts that people do not report', 'Palaces are no longer of interest to archaeologists', 'People in the past produced less trash than we do', 'Written records are usually more honest than trash'], why: '쓰레기는 꾸미지 않은 삶을 보여 줍니다. 다만 끝에서는 글과 쓰레기가 둘 다 필요하다고 했습니다.' },
                        { q: 'What did the Tucson study find?', choices: ['People\'s answers differed from the evidence in their garbage', 'People refused to answer questions about what they drank', 'People threw away most of the healthy food they had bought', 'People drank less beer than the researchers had expected'], why: '`The two accounts did not match`. 말로는 맥주를 적게 마신다고 했지만 빈 캔은 더 많았습니다.' },
                        { q: 'Why might an ancient dump give a false picture of a diet?', choices: ['Plant remains disappear while bones last', 'Animals carried away most of the bones', 'Villagers buried their vegetables elsewhere', 'Metal tools damaged the remains of food'], why: '채소는 썩고 뼈는 남으니 고기만 먹은 듯 보입니다.' },
                        { q: 'What does the speaker mean by "an ordinary Tuesday"?', choices: ['Everyday life that no one thought to record', 'The day on which garbage was usually collected', 'A day when people rested instead of working', 'An important event that was soon forgotten'], why: '기억되고 싶은 모습과 맞세운, 아무 날도 아닌 보통 날의 삶입니다.' },
                    ],
                },
            ],
        },
    ],
}
