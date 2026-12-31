/** Every component in every state, for developers: `/dev/components`. */
import { Bell, Languages, Trash2 } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import type { Tone } from '../extensions/types';
import {
  BarAction,
  Button,
  Card,
  Checkbox,
  Chip,
  Cover,
  EmptyState,
  ErrorState,
  GridSkeleton,
  IconButton,
  InfoRow,
  KeyValueGrid,
  ListCard,
  ListRow,
  Notice,
  Page,
  PickerSheet,
  ProgressBar,
  QuestionCard,
  Range,
  RowsSkeleton,
  SearchField,
  Section,
  SegmentedControl,
  Select,
  SelectionBar,
  SettingRow,
  SettingsGroup,
  Sheet,
  StatGrid,
  StatusChip,
  StepTracker,
  Switch,
  Tabs,
  Tile,
  TileMore,
  TrackList,
  TrackRow,
  useToast,
} from '../ui';

const TONES: Tone[] = ['ok', 'warn', 'bad', 'info', 'idle'];
const LONG = 'A very long title that does not fit into one line of a narrow window';
const OPTIONS = ['one', 'two', 'three'].map((value) => ({ value, label: `Option ${value}` }));
const SETTINGS = {
  values: { plain: 1, own: 2, locked: 3 },
  defaults: { plain: 1, own: 1, locked: 3 },
  customized: ['own'],
  locked: { locked: 'translation_disabled' },
  recent_languages: [],
};

function Row({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap items-center gap-2">{children}</div>;
}

function Actions() {
  const toast = useToast();
  const [sheet, setSheet] = useState(false);
  const [picker, setPicker] = useState(false);
  const [picked, setPicked] = useState('one');
  return (
    <Section title="Actions and sheets">
      {(['primary', 'secondary', 'ghost', 'danger'] as const).map((variant) => (
        <Row key={variant}>
          <Button variant={variant}>{variant}</Button>
          <Button variant={variant} icon={Languages}>
            icon
          </Button>
          <Button variant={variant} loading>
            loading
          </Button>
          <Button variant={variant} disabled>
            disabled
          </Button>
          <Button variant={variant} size="sm">
            small
          </Button>
        </Row>
      ))}
      <Row>
        <IconButton icon={Bell} label="Show a toast" onClick={() => toast('A toast')} />
        <IconButton icon={Trash2} label="Disabled" onClick={() => undefined} disabled />
        <Button onClick={() => setSheet(true)}>Sheet</Button>
        <Button onClick={() => setPicker(true)}>Picker: {picked}</Button>
      </Row>
      <Sheet open={sheet} title="Sheet" onClose={() => setSheet(false)}>
        <p className="text-small text-muted">Closes on Esc, beside it and on “back”.</p>
      </Sheet>
      <PickerSheet
        open={picker}
        title="Picker"
        options={[...OPTIONS, { value: 'four', label: 'Option four', caption: 'a caption' }]}
        value={picked}
        onPick={setPicked}
        onClose={() => setPicker(false)}
      />
    </Section>
  );
}

function Inputs() {
  const [words, setWords] = useState('');
  const [value, setValue] = useState('one');
  const [on, setOn] = useState(true);
  const [share, setShare] = useState(30);
  return (
    <Section title="Inputs">
      <SearchField value={words} onChange={setWords} placeholder="Search field" />
      <Tabs label="Tabs" options={OPTIONS} value={value} onChange={setValue} />
      <Row>
        <SegmentedControl
          label="Segments"
          options={OPTIONS}
          value={value}
          onChange={setValue}
        />
        <Select label="Select" options={OPTIONS} value={value} onChange={setValue} />
        <span id="dev-switch" className="text-small">
          Switch
        </span>
        <Switch labelledBy="dev-switch" checked={on} onChange={setOn} />
        <span className="ms-4">
          <Switch labelledBy="dev-switch" checked={false} onChange={setOn} disabled />
        </span>
      </Row>
      <Range
        label="Range"
        value={share}
        min={0}
        max={100}
        step={5}
        format={(percent) => `${percent}%`}
        onSave={setShare}
      />
      <SettingsGroup title="Settings">
        {Object.keys(SETTINGS.values).map((key) => (
          <SettingRow<typeof SETTINGS.values>
            key={key}
            title={`Setting: ${key}`}
            description="What it does"
            setting={key as keyof typeof SETTINGS.values}
            settings={SETTINGS}
            onReset={() => undefined}
          >
            {(labelId, locked) => (
              <Switch labelledBy={labelId} checked={on} onChange={setOn} disabled={locked} />
            )}
          </SettingRow>
        ))}
        <InfoRow label="A fact">
          <span className="text-small text-muted">42</span>
        </InfoRow>
      </SettingsGroup>
    </Section>
  );
}

function Lists() {
  return (
    <Section title="Lists">
      <ListCard>
        <ListRow
          thumb={<Cover slot="thumb" alt="" />}
          title={LONG}
          subtitle={LONG}
          trailing={<Chip tone="ok">chip</Chip>}
        />
        <ListRow thumb={<Cover slot="thumb" alt="" round />} title="A link" to="/" />
        <ListRow thumb={<Cover slot="thumb" alt="" />} title="Selected" to="/" selected>
          <ProgressBar percent={40} label="Progress" />
        </ListRow>
      </ListCard>
      <TrackList tracks={[1, 2, 3, 4]} discOf={(number) => (number > 3 ? 2 : 1)}>
        {(number) => (
          <TrackRow
            key={number}
            number={number}
            title={number === 2 ? LONG : `Track ${number}`}
            durationMs={200_000 + number}
            format={number === 2 ? 'MP3 320' : null}
            notRequested={number === 3}
            lyrics={{
              status: ['translated', 'untranslated', 'failed', 'not_found'][number - 1],
              synced: true,
              language: 'en',
            }}
            details={number === 1 ? <p className="text-small">Details</p> : undefined}
          />
        )}
      </TrackList>
    </Section>
  );
}

export default function ComponentsPage() {
  return (
    <Page title="Components" width="text">
      <Actions />
      <Inputs />
      <Section title="Status">
        <Row>
          {TONES.map((tone) => (
            <Chip key={tone} tone={tone}>
              {tone}
            </Chip>
          ))}
          {['queued', 'processing_lyrics', 'completed', 'failed', 'nobody_knows'].map(
            (status) => (
              <StatusChip key={status} status={status} />
            ),
          )}
        </Row>
        {TONES.map((tone) => (
          <Notice key={tone} tone={tone}>
            {`A notice: ${LONG}`}
          </Notice>
        ))}
        <StepTracker steps={['Queued', 'Importing', 'Lyrics', 'Completed']} current={1} />
        <ProgressBar percent={65} label="Progress" />
      </Section>
      <Section title="Cards">
        <Card>A card</Card>
        <Tile to="/">
          <h3 className="text-card-title">A tile</h3>
          <StatGrid
            stats={[
              { label: 'artists', value: 12 },
              { label: 'albums', value: 1480 },
              { label: 'unknown', value: null },
            ]}
          />
          <TileMore>Open</TileMore>
        </Tile>
        <QuestionCard
          title="A question?"
          body="What the answer changes."
          yes="Yes"
          no="No"
          pending={false}
          error="The answer was not taken"
          onAnswer={() => undefined}
        />
        <Card flat>
          <KeyValueGrid
            items={[
              { label: 'Loudness', value: '-9.3 LUFS' },
              { label: 'Peak', value: '0.988' },
            ]}
          />
        </Card>
      </Section>
      <Lists />
      <Section title="Choosing">
        <Row>
          <Checkbox checked={false} />
          <Checkbox checked />
          <Checkbox round checked={false} />
          <Checkbox round checked />
        </Row>
        <SelectionBar count={3} onCancel={() => undefined}>
          <BarAction icon={Trash2} label="Delete" onClick={() => undefined} />
        </SelectionBar>
      </Section>
      <Section title="States">
        <EmptyState title="Nothing here" hint="What will appear, and how." />
        <ErrorState message="It did not work" onRetry={() => undefined} />
        <RowsSkeleton rows={2} />
        <GridSkeleton cards={4} />
      </Section>
    </Page>
  );
}
